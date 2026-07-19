from django.core.management.base import BaseCommand
from django.db import transaction

from accounts.models import CustomerProfile, User, WorkshopOwnerProfile
from workshop.models import Workshop


def valid_national_id(prefix9: str) -> str:
    total = sum(int(prefix9[i]) * (10 - i) for i in range(9)) % 11
    check = total if total < 2 else 11 - total
    return f'{prefix9}{check}'


class Command(BaseCommand):
    help = 'Create demo customer and workshop users for Mechanic Hamrah'

    def handle(self, *args, **options):
        password = '09334519059'
        specs = [
            {
                'phone': '09301045025',
                'flow': 'workshop',
                'first_name': 'کارگاه',
                'last_name': 'دمو',
                'national_id': valid_national_id('001034082'),
                'business_name': 'کارگاه دمو مکانیک همراه',
            },
            {
                'phone': '09301045024',
                'flow': 'customer',
                'first_name': 'مشتری',
                'last_name': 'دمو',
                'national_id': valid_national_id('001034083'),
            },
        ]

        with transaction.atomic():
            for spec in specs:
                phone = spec['phone']
                user = User.objects.filter(username=phone).first() or User.objects.filter(phone=phone).first()
                if not user:
                    user = User(
                        username=phone,
                        phone=phone,
                        first_name=spec['first_name'],
                        last_name=spec['last_name'],
                        national_id=spec['national_id'],
                        email=f'{phone}@mechanichamrah.local',
                        is_active=True,
                        valid_phone=True,
                    )
                    user.password = password
                    user.save()
                else:
                    user.phone = phone
                    user.username = phone
                    user.first_name = spec['first_name']
                    user.last_name = spec['last_name']
                    user.national_id = spec['national_id']
                    user.is_active = True
                    user.valid_phone = True
                    if not user.email:
                        user.email = f'{phone}@mechanichamrah.local'
                    user.save()
                    user.set_password(password)
                    user.save(update_fields=['password'])

                if spec['flow'] == 'workshop':
                    profile, _ = WorkshopOwnerProfile.objects.update_or_create(
                        user=user,
                        defaults={
                            'phone': phone,
                            'national_id': spec['national_id'],
                            'is_verified': True,
                            'is_workshop_owner': True,
                        },
                    )
                    Workshop.objects.update_or_create(
                        owner=user,
                        defaults={
                            'name': spec['business_name'],
                            'phone': phone,
                            'address': 'تهران — کارگاه دمو',
                            'working_hours': '۹ تا ۱۸',
                            'service_type': Workshop.SERVICE_BOTH,
                        },
                    )
                    self.stdout.write(self.style.SUCCESS(
                        f'workshop ready: {phone} / {password} -> /auth/workshop/login/'
                    ))
                else:
                    CustomerProfile.objects.update_or_create(
                        user=user,
                        defaults={
                            'phone': phone,
                            'national_id': spec['national_id'],
                            'is_verified': True,
                        },
                    )
                    self.stdout.write(self.style.SUCCESS(
                        f'customer ready: {phone} / {password} -> /auth/customer/login/'
                    ))
