import requests
from django.conf import settings
from django.db.models import Q
from django.db import transaction
from .models import UserBale, WaitingUser, ChatSession, Message, PhoneWaiting, BaleUserBinding
from accounts.models import User
from django.utils import timezone
from work.models import WorkTask
from .utils import _send_and_log


# -------------------
# ارسال پیام
# -------------------
def send_message(chat_id, text):
    url = f"https://tapi.bale.ai/bot{settings.BOT_TOKEN}/sendMessage"

    _send_and_log(
        method='POST',
        url=url,
        json={'chat_id': chat_id, 'text': text}
    )


# -------------------
# گرفتن کاربر
# -------------------
def get_user(bale_id):
    user, _ = UserBale.objects.get_or_create(bale_id=bale_id)
    return user


def normalize_phone(value: str) -> str:
    if not value:
        return ""
    digits = "".join([c for c in str(value) if c.isdigit()])
    # project expects max 11 digits (like 0912...)
    return digits[:11]


def bind_bale_to_phone(bale_user: UserBale, phone: str):
    phone = normalize_phone(phone)
    if len(phone) != 11:
        return False, "شماره تلفن باید ۱۱ رقم باشد"

    the_user = User.objects.filter(phone=phone).first()
    if not the_user:
        return False, "این شماره در کاربران سایت پیدا نشد"

    BaleUserBinding.objects.update_or_create(
        user=the_user,
        bale_user=bale_user,
        defaults={},
    )
    PhoneWaiting.objects.filter(user=bale_user).delete()
    return True, None


def get_binding_for_user(the_user: User):
    return BaleUserBinding.objects.select_related('bale_user').filter(user=the_user).first()


def get_online_bale_users_for_org(org):
    """
    Online users are those with an active ChatSession AND have a BaleUserBinding.
    """
    active_sessions = ChatSession.objects.filter(is_active=True)
    bale_ids = set()
    for s in active_sessions.iterator():
        bale_ids.add(s.user1_id)
        bale_ids.add(s.user2_id)

    return BaleUserBinding.objects.select_related('bale_user', 'user').filter(
        bale_user_id__in=bale_ids,
        user__org=org,
    )


def is_user_online(the_user: User) -> bool:
    org = getattr(the_user, "org", None)
    if not org:
        return False
    return get_online_bale_users_for_org(org).filter(user=the_user).exists()


def send_message_to_bound_user(the_user: User, text: str) -> bool:
    """
    Send a Bale message to a site user if they have connected Bale.
    Returns True only when message is sent via Bale.
    """
    if not the_user:
        return False

    binding = get_binding_for_user(the_user)
    if not binding:
        return False

    send_message(binding.bale_user.bale_id, text)
    return True


# -------------------
# گرفتن سشن فعال
# -------------------
def get_active_session(user):
    return ChatSession.objects.filter(
        is_active=True
    ).filter(
        Q(user1=user) | Q(user2=user)
    ).first()


# -------------------
# شروع چت
# -------------------
@transaction.atomic
def start_chat(user):
    # Ask for phone only when user is not bound yet.
    if not BaleUserBinding.objects.filter(bale_user=user).exists():
        PhoneWaiting.objects.update_or_create(user=user, defaults={})
        send_message(user.bale_id, "شمارتو بفرست (مثال: 0912********)")
        return
    elif BaleUserBinding.objects.filter(bale_user=user).exists():
        send_message(user.bale_id, "خوش برگشتید.")
        return
    else:
        send_message(user.bale_id, 'خوش آمدید.')
        return

    # # اگر داخل چت هست
    # if get_active_session(user):
    #     send_message(user.bale_id, "شما در چت هستید")
    #     return

    # # اگر داخل صف هست
    # if WaitingUser.objects.filter(user=user).exists():
    #     send_message(user.bale_id, "در صف هستی...")
    #     return

    # # گرفتن نفر از صف
    # waiting = WaitingUser.objects.select_for_update().exclude(user=user).first()

    # if waiting:
    #     partner = waiting.user
    #     waiting.delete()

    #     session = ChatSession.objects.create(
    #         user1=user,
    #         user2=partner
    #     )

    #     send_message(user.bale_id, "وصل شدی 👤")
    #     send_message(partner.bale_id, "وصل شدی 👤")

    # else:
    #     WaitingUser.objects.create(user=user)
    #     send_message(user.bale_id, "منتظر کاربر دیگر...")


@transaction.atomic
def today_tasks(bale_user):
    """
    ارسال پیام تسک‌های امروز کاربر به حساب بله‌ی او.
    """
    try:
        binding = BaleUserBinding.objects.select_related("bale_user").get(
            bale_user=bale_user
        )
    except BaleUserBinding.DoesNotExist:
        return False

    today = timezone.now().date()

    tasks = WorkTask.objects.filter(deadline=today, assigned_to=binding.user)

    if tasks.exists():
        lines = [f"- {t.title}" for t in tasks]
        body = "\n".join(lines)
        message = f"تسک های امروز شما:\n\n{body}"
    else:
        message = "امروز تسک خاصی ندارید."

    send_message(binding.bale_user.bale_id, message)
    return True



def handle_message(user, text):
    session = get_active_session(user)

    if not session:
        send_message(user.bale_id, "چتی فعال نیست")
        return

    partner = session.user2 if session.user1 == user else session.user1

    Message.objects.create(
        sender=user,
        receiver=partner,
        text=text,
        session=session
    )

    send_message(partner.bale_id, text)


def maybe_handle_phone_onboarding(user: UserBale, text: str):
    """
    After "/start" we ask phone. The next text should be phone number.
    """
    if not PhoneWaiting.objects.filter(user=user).exists():
        return False

    ok, err = bind_bale_to_phone(user, text)
    if ok:
        send_message(user.bale_id, "ثبت شد. داشبورد پیام در دسترس شماست.")
    else:
        send_message(user.bale_id, f"خطا: {err}")
    return True


# -------------------
# قطع چت
# -------------------
def disconnect(user):
    session = get_active_session(user)

    if not session:
        send_message(user.bale_id, "چتی فعال نیست")
        return

    partner = session.user2 if session.user1 == user else session.user1

    # محدودیت
    user.disconnect_count += 1
    user.save()

    if user.disconnect_count >= 5 and not user.is_premium:
        send_message(user.bale_id, "اشتراک رایگان تموم شد ❌")
        return

    session.is_active = False
    session.save()

    send_message(user.bale_id, "چت قطع شد")
    send_message(partner.bale_id, "طرف مقابل خارج شد ❌")

    start_chat(user)