from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from accounts.mh_auth_services import (
    build_user_payload,
    request_otp_login,
    request_otp_register,
    resend_otp,
    verify_otp,
)
from blog.models import Article, Category
from intro.models import CompanyBrand, ContactUs, License

from .permissions import IsCustomer, IsWorkshopOwner, IsMhToolsUser
from .serializers import (
    ArticleDetailSerializer,
    ArticleListSerializer,
    CategorySerializer,
    ContactSerializer,
    CustomerRegisterSerializer,
    OtpVerifySerializer,
    PhoneSerializer,
    ResendOtpSerializer,
    WorkshopRegisterSerializer,
)


def _api_result(result):
    status_code = result.pop('status', 200)
    return Response(result, status=status_code)


def _issue_tokens(user):
    refresh = RefreshToken.for_user(user)
    return {
        'access': str(refresh.access_token),
        'refresh': str(refresh),
    }


class MHAuthAPIView(APIView):
    permission_classes = [AllowAny]
    flow_type = 'customer'


class MHRegisterAPIView(MHAuthAPIView):
    serializer_class = CustomerRegisterSerializer

    def post(self, request):
        serializer = self.serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)
        return _api_result(request_otp_register(self.flow_type, serializer.validated_data))


class MHLoginAPIView(MHAuthAPIView):
    serializer_class = PhoneSerializer

    def post(self, request):
        serializer = self.serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)
        return _api_result(request_otp_login(self.flow_type, serializer.validated_data))


class MHVerifyAPIView(MHAuthAPIView):
    def post(self, request):
        serializer = OtpVerifySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        result = verify_otp(
            self.flow_type,
            serializer.validated_data['session_token'],
            serializer.validated_data['otp'],
        )
        if result.get('success'):
            user = result.pop('user')
            result['tokens'] = _issue_tokens(user)
            result['user'] = build_user_payload(user)
        return _api_result(result)


class MHResendOtpAPIView(MHAuthAPIView):
    def post(self, request):
        serializer = ResendOtpSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return _api_result(resend_otp(self.flow_type, serializer.validated_data['session_token']))


class CustomerRegisterAPIView(MHRegisterAPIView):
    flow_type = 'customer'
    serializer_class = CustomerRegisterSerializer


class CustomerLoginAPIView(MHLoginAPIView):
    flow_type = 'customer'


class CustomerVerifyAPIView(MHVerifyAPIView):
    flow_type = 'customer'


class CustomerResendOtpAPIView(MHResendOtpAPIView):
    flow_type = 'customer'


class WorkshopRegisterAPIView(MHRegisterAPIView):
    flow_type = 'workshop'
    serializer_class = WorkshopRegisterSerializer


class WorkshopLoginAPIView(MHLoginAPIView):
    flow_type = 'workshop'


class WorkshopVerifyAPIView(MHVerifyAPIView):
    flow_type = 'workshop'


class WorkshopResendOtpAPIView(MHResendOtpAPIView):
    flow_type = 'workshop'


class MeAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(build_user_payload(request.user))


class ArticleListAPIView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = ArticleListSerializer

    def get_queryset(self):
        from blog.services import filter_articles_by_audience, resolve_audience_from_request

        audience = self.request.query_params.get('audience', '')
        if not audience:
            audience = resolve_audience_from_request(self.request)
        return filter_articles_by_audience(Article.published.all(), audience)


class ArticleDetailAPIView(generics.RetrieveAPIView):
    permission_classes = [AllowAny]
    serializer_class = ArticleDetailSerializer
    lookup_field = 'slug'

    def get_queryset(self):
        from blog.services import allowed_audiences_for_user

        allowed = allowed_audiences_for_user(self.request.user)
        return Article.published.filter(audience__in=allowed)


class CategoryListAPIView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = CategorySerializer
    queryset = Category.objects.all()


class ContactAPIView(generics.CreateAPIView):
    permission_classes = [AllowAny]
    serializer_class = ContactSerializer
    queryset = ContactUs.objects.all()


class HomeAPIView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        from blog.services import filter_articles_by_audience

        articles = filter_articles_by_audience(Article.published.all(), 'customer')[:3]
        workshop_articles = filter_articles_by_audience(Article.published.all(), 'workshop')[:3]
        return Response({
            'articles': ArticleListSerializer(articles, many=True, context={'request': request}).data,
            'workshop_articles': ArticleListSerializer(
                workshop_articles, many=True, context={'request': request},
            ).data,
            'company_brands': [
                {'id': b.pk, 'title': b.title, 'image': request.build_absolute_uri(b.image.url) if b.image else None}
                for b in CompanyBrand.objects.all()
            ],
            'licenses': [
                {'id': l.pk, 'title': l.title, 'image': request.build_absolute_uri(l.image.url) if l.image else None}
                for l in License.objects.all()
            ],
        })


class ToolsIndexAPIView(APIView):
    permission_classes = [IsMhToolsUser]

    def get(self, request):
        from tools import services as tool_services
        return Response(tool_services.get_tools_api_payload())


class PriceEstimateAPIView(APIView):
    permission_classes = [IsMhToolsUser]

    def post(self, request):
        from tools import services as tool_services

        vehicle_type = request.data.get('vehicle_type', 'sedan')
        service_type = request.data.get('service_type', 'oil')
        return Response(tool_services.estimate_service_price(vehicle_type, service_type))


class OnlineServicePricesAPIView(APIView):
    permission_classes = [IsMhToolsUser]

    def get(self, request):
        from tools import services as tool_services

        vehicle_type = request.query_params.get('vehicle_type')
        return Response({
            'prices': tool_services.get_online_service_prices(vehicle_type or None),
        })


class PartsSearchAPIView(APIView):
    permission_classes = [IsMhToolsUser]

    def get(self, request):
        from tools import part_services

        slug = request.query_params.get('slug', '').strip()
        search_id = request.query_params.get('sid', '').strip()
        if slug:
            part = part_services.get_part_by_slug(slug, search_id=search_id or None)
            if not part:
                return Response({'error': 'قطعه یافت نشد.'}, status=404)
            return Response({'part': part})

        query = request.query_params.get('q', '').strip()
        results, source = part_services.search_parts(query, limit=12)
        return Response({
            'results': results,
            'count': len(results),
            'query': query,
            'source': source or ('torob' if results and results[0].get('torob_live') else 'catalog'),
            'torob_error': source == 'torob_captcha',
        })


class OilIntervalAPIView(APIView):
    permission_classes = [IsMhToolsUser]

    def post(self, request):
        from tools import services as tool_services

        try:
            current_km = int(request.data.get('current_km', 0))
            last_oil_km = int(request.data.get('last_oil_km', 0))
            interval_km = int(request.data.get('interval_km', 5000))
        except (TypeError, ValueError):
            return Response({'error': 'مقادیر کیلومتر نامعتبر است'}, status=400)
        result = tool_services.calculate_oil_interval(current_km, last_oil_km, interval_km)
        return Response(result)


class TirePressureAPIView(APIView):
    permission_classes = [IsMhToolsUser]

    def post(self, request):
        from tools import services as tool_services

        vehicle_type = request.data.get('vehicle_type', 'sedan')
        load_heavy = bool(request.data.get('load_heavy', False))
        return Response(tool_services.get_tire_pressure(vehicle_type, load_heavy=load_heavy))


class FuelConsumptionAPIView(APIView):
    permission_classes = [IsMhToolsUser]

    def post(self, request):
        from tools import services as tool_services

        try:
            distance_km = float(request.data.get('distance_km', 0))
            fuel_liters = float(request.data.get('fuel_liters', 0))
            fuel_price = float(request.data.get('fuel_price_per_liter', 0))
        except (TypeError, ValueError):
            return Response({'error': 'مقادیر نامعتبر است'}, status=400)
        result = tool_services.calculate_fuel_consumption(distance_km, fuel_liters, fuel_price)
        if result is None:
            return Response({'error': 'مسافت و مصرف سوخت باید بزرگ‌تر از صفر باشد'}, status=400)
        return Response(result)


class MaintenanceChecklistAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        from tools.services import get_maintenance_checklist_items
        return Response({'items': get_maintenance_checklist_items()})


class FindWorkshopAPIView(APIView):
    permission_classes = [IsMhToolsUser]

    def get(self, request):
        from tools import services as tool_services

        query = request.query_params.get('q', '')
        service_type = request.query_params.get('service', '')
        sort = request.query_params.get('sort', 'rating')
        workshops = tool_services.search_workshops(query, service_type, sort=sort)
        results = [tool_services.serialize_workshop(w, request.user) for w in workshops]
        return Response({'results': results, 'count': len(results)})


class BusinessCategoriesAPIView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        from workshop.services import get_active_business_categories, serialize_business_category
        categories = [serialize_business_category(c) for c in get_active_business_categories()]
        return Response({'categories': categories})


class UnitConverterAPIView(APIView):
    permission_classes = [IsMhToolsUser]

    def post(self, request):
        from tools import services as tool_services
        try:
            value = float(request.data.get('value', 0))
        except (TypeError, ValueError):
            return Response({'error': 'مقدار نامعتبر است'}, status=400)
        result = tool_services.convert_unit(request.data.get('conversion', ''), value)
        if not result:
            return Response({'error': 'نوع تبدیل نامعتبر است'}, status=400)
        return Response(result)


class PartsMarkupAPIView(APIView):
    permission_classes = [IsMhToolsUser]

    def post(self, request):
        from tools import services as tool_services
        try:
            cost = int(request.data.get('cost', 0))
            markup = float(request.data.get('markup_percent', 0))
            discount = float(request.data.get('discount_percent', 0))
        except (TypeError, ValueError):
            return Response({'error': 'مقادیر نامعتبر است'}, status=400)
        return Response(tool_services.calculate_parts_markup(cost, markup, discount))


class LaborCostAPIView(APIView):
    permission_classes = [IsMhToolsUser]

    def post(self, request):
        from tools import services as tool_services
        try:
            hours = float(request.data.get('labor_hours', 0))
            rate = int(request.data.get('hourly_rate', 0))
            parts = int(request.data.get('parts_total', 0))
            tax = float(request.data.get('tax_percent', 0))
        except (TypeError, ValueError):
            return Response({'error': 'مقادیر نامعتبر است'}, status=400)
        return Response(tool_services.calculate_labor_cost(hours, rate, parts, tax))


class OilViscosityAPIView(APIView):
    permission_classes = [IsMhToolsUser]

    def post(self, request):
        from tools import services as tool_services
        return Response(tool_services.recommend_oil_viscosity(
            request.data.get('climate', 'mild'),
            request.data.get('engine_type', 'petrol'),
        ))


class TorqueGuideAPIView(APIView):
    permission_classes = [IsMhToolsUser]

    def get(self, request):
        from tools import services as tool_services
        return Response({'items': tool_services.get_torque_reference()})


class ObdCodesAPIView(APIView):
    permission_classes = [IsMhToolsUser]

    def get(self, request):
        from tools import services as tool_services
        return Response({'codes': tool_services.get_obd_codes()})


class BatteryGuideAPIView(APIView):
    permission_classes = [IsMhToolsUser]

    def get(self, request):
        from tools import services as tool_services
        return Response(tool_services.get_battery_guide())


class WarningLightsAPIView(APIView):
    permission_classes = [IsMhToolsUser]

    def get(self, request):
        from tools import services as tool_services
        return Response({'lights': tool_services.get_warning_lights()})


class WorkshopDashboardAPIView(APIView):
    permission_classes = [IsWorkshopOwner]

    def get(self, request):
        from workshop.services import (
            get_user_workshop,
            ensure_workshop_for_owner,
            workshop_dashboard_stats,
            get_listing_status,
        )

        workshop = get_user_workshop(request.user) or ensure_workshop_for_owner(request.user)
        if not workshop:
            return Response({
                'business_name': request.user.first_name or '',
                'workshop': None,
                'stats': {
                    'customers_count': 0,
                    'invoices_today': 0,
                    'reminders_active': 0,
                    'revenue_today': 0,
                    'invoices_paid': 0,
                    'invoices_pending': 0,
                },
                'listing_status': None,
                'quick_links': _workshop_quick_links(),
            })

        stats = workshop_dashboard_stats(workshop)
        from workshop.models import WorkshopAppointment
        from workshop.services import serialize_appointment

        pending = workshop.appointments.filter(
            status=WorkshopAppointment.STATUS_PENDING,
        ).select_related('customer', 'customer_vehicle')[:5]
        return Response({
            'business_name': workshop.name,
            'workshop': {'id': workshop.pk, 'name': workshop.name},
            'stats': stats,
            'pending_appointments': [serialize_appointment(a) for a in pending],
            'listing_status': get_listing_status(workshop),
            'quick_links': _workshop_quick_links(),
        })


class WorkshopInvoiceListCreateAPIView(APIView):
    permission_classes = [IsWorkshopOwner]

    def get(self, request):
        from workshop.services import get_user_workshop, ensure_workshop_for_owner, serialize_invoice, link_customer_vehicle

        workshop = get_user_workshop(request.user) or ensure_workshop_for_owner(request.user)
        invoices = workshop.invoices.select_related('customer', 'vehicle').prefetch_related('items')[:50]
        return Response({'invoices': [serialize_invoice(inv) for inv in invoices]})

    def post(self, request):
        from django.db import transaction
        from workshop.models import WorkshopCustomer, Vehicle, Invoice, InvoiceItem
        from workshop.services import get_user_workshop, ensure_workshop_for_owner, generate_invoice_number

        workshop = get_user_workshop(request.user) or ensure_workshop_for_owner(request.user)
        customer_id = request.data.get('customer_id')
        vehicle_id = request.data.get('vehicle_id')
        status = request.data.get('status') or Invoice.STATUS_PAID
        if status not in (Invoice.STATUS_PAID, Invoice.STATUS_PENDING):
            status = Invoice.STATUS_PAID
        notes = request.data.get('notes', '')
        items = request.data.get('items') or []

        if not customer_id:
            return Response({'error': 'مشتری الزامی است.'}, status=400)
        if not items:
            return Response({'error': 'حداقل یک قلم فاکتور لازم است.'}, status=400)

        try:
            customer = workshop.customers.get(pk=customer_id)
        except WorkshopCustomer.DoesNotExist:
            return Response({'error': 'مشتری یافت نشد.'}, status=404)

        vehicle = None
        if vehicle_id:
            try:
                vehicle = Vehicle.objects.get(pk=vehicle_id, customer__workshop=workshop)
            except Vehicle.DoesNotExist:
                return Response({'error': 'خودرو یافت نشد.'}, status=404)

        with transaction.atomic():
            invoice = Invoice.objects.create(
                workshop=workshop,
                customer=customer,
                vehicle=vehicle,
                invoice_number=generate_invoice_number(workshop),
                status=status,
                notes=notes,
                total_amount=0,
            )
            total = 0
            for row in items:
                title = (row.get('title') or '').strip()
                quantity = int(row.get('quantity') or 1)
                unit_price = int(row.get('unit_price') or 0)
                if not title or unit_price < 0 or quantity < 1:
                    continue
                item = InvoiceItem.objects.create(
                    invoice=invoice,
                    title=title,
                    quantity=quantity,
                    unit_price=unit_price,
                )
                total += item.line_total
            invoice.total_amount = total
            invoice.save(update_fields=['total_amount'])
            if vehicle:
                link_customer_vehicle(vehicle)

        from workshop.services import serialize_invoice
        return Response(serialize_invoice(invoice), status=201)


class WorkshopAccountingReportAPIView(APIView):
    permission_classes = [IsWorkshopOwner]

    def get(self, request):
        from workshop.services import get_user_workshop, ensure_workshop_for_owner
        from workshop.accounting_services import build_accounting_api_payload, PERIOD_MONTH

        workshop = get_user_workshop(request.user) or ensure_workshop_for_owner(request.user)
        if not workshop:
            return Response({'error': 'کارگاه یافت نشد.'}, status=404)

        period = request.query_params.get('period', PERIOD_MONTH)
        date_from = request.query_params.get('from', '')
        date_to = request.query_params.get('to', '')
        return Response(build_accounting_api_payload(workshop, period, date_from, date_to))


class WorkshopExpenseListCreateAPIView(APIView):
    permission_classes = [IsWorkshopOwner]

    def get(self, request):
        from workshop.services import get_user_workshop, ensure_workshop_for_owner
        from workshop.accounting_services import serialize_expense

        workshop = get_user_workshop(request.user) or ensure_workshop_for_owner(request.user)
        expenses = workshop.expenses.all()[:100]
        return Response({'expenses': [serialize_expense(e) for e in expenses]})

    def post(self, request):
        from django.utils import timezone
        from workshop.models import WorkshopExpense
        from workshop.services import get_user_workshop, ensure_workshop_for_owner
        from workshop.accounting_services import serialize_expense

        workshop = get_user_workshop(request.user) or ensure_workshop_for_owner(request.user)
        try:
            amount = int(request.data.get('amount', 0))
        except (TypeError, ValueError):
            return Response({'error': 'مبلغ نامعتبر است.'}, status=400)

        title = (request.data.get('title') or '').strip()
        if not title or amount <= 0:
            return Response({'error': 'عنوان و مبلغ الزامی است.'}, status=400)

        expense_date = request.data.get('expense_date') or timezone.localdate().isoformat()
        expense = WorkshopExpense.objects.create(
            workshop=workshop,
            title=title,
            category=request.data.get('category', WorkshopExpense.CATEGORY_OTHER),
            amount=amount,
            expense_date=expense_date,
            payment_method=request.data.get('payment_method', WorkshopExpense.PAYMENT_CASH),
            vendor=request.data.get('vendor', ''),
            notes=request.data.get('notes', ''),
        )
        return Response(serialize_expense(expense), status=201)


class WorkshopCustomerCreateAPIView(APIView):
    permission_classes = [IsWorkshopOwner]

    def get(self, request):
        from workshop.services import get_user_workshop, ensure_workshop_for_owner, serialize_workshop_customer

        workshop = get_user_workshop(request.user) or ensure_workshop_for_owner(request.user)
        customers = workshop.customers.prefetch_related('vehicles').order_by('-created_at')[:100]
        return Response({'customers': [serialize_workshop_customer(c) for c in customers]})

    def post(self, request):
        from workshop.models import WorkshopCustomer
        from workshop.services import get_user_workshop, ensure_workshop_for_owner

        workshop = get_user_workshop(request.user) or ensure_workshop_for_owner(request.user)
        full_name = (request.data.get('full_name') or '').strip()
        phone = (request.data.get('phone') or '').strip()
        notes = request.data.get('notes', '')

        if not full_name or not phone:
            return Response({'error': 'نام و تلفن الزامی است.'}, status=400)

        customer, created = WorkshopCustomer.objects.get_or_create(
            workshop=workshop,
            phone=phone,
            defaults={'full_name': full_name, 'notes': notes},
        )
        if not created:
            customer.full_name = full_name
            customer.notes = notes
            customer.save(update_fields=['full_name', 'notes'])

        return Response({
            'id': customer.pk,
            'full_name': customer.full_name,
            'phone': customer.phone,
        }, status=201 if created else 200)


class WorkshopFeaturedUpgradeAPIView(APIView):
    permission_classes = [IsWorkshopOwner]

    def post(self, request):
        from workshop.services import get_user_workshop, ensure_workshop_for_owner, upgrade_to_featured, get_listing_status

        workshop = get_user_workshop(request.user) or ensure_workshop_for_owner(request.user)
        ok, error = upgrade_to_featured(workshop)
        if not ok:
            return Response({'error': error, 'listing_status': get_listing_status(workshop)}, status=400)
        return Response({'success': True, 'listing_status': get_listing_status(workshop)})


class WorkshopReviewAPIView(APIView):
    permission_classes = [IsCustomer]

    def post(self, request, workshop_id):
        from workshop.models import Workshop
        from workshop.services import submit_workshop_review
        from tools.services import serialize_workshop

        try:
            rating = int(request.data.get('rating', 0))
        except (TypeError, ValueError):
            return Response({'error': 'امتیاز نامعتبر است.'}, status=400)

        try:
            workshop = Workshop.objects.get(pk=workshop_id)
        except Workshop.DoesNotExist:
            return Response({'error': 'کارگاه یافت نشد.'}, status=404)

        _review, error = submit_workshop_review(
            workshop, request.user, rating, request.data.get('comment', ''),
        )
        if error:
            return Response({'error': error}, status=400)

        workshop.refresh_from_db()
        return Response({'success': True, 'workshop': serialize_workshop(workshop, request.user)})


class WorkshopReviewsListAPIView(APIView):
    permission_classes = [IsMhToolsUser]

    def get(self, request, workshop_id):
        from workshop.models import Workshop, WorkshopReview
        from workshop.services import serialize_workshop_review

        try:
            workshop = Workshop.objects.get(pk=workshop_id)
        except Workshop.DoesNotExist:
            return Response({'error': 'کارگاه یافت نشد.'}, status=404)

        reviews = WorkshopReview.objects.filter(workshop=workshop).select_related('customer')[:20]
        return Response({
            'workshop_id': workshop.pk,
            'average_rating': float(workshop.average_rating or 0),
            'review_count': workshop.review_count,
            'reviews': [serialize_workshop_review(r) for r in reviews],
        })


class CustomerVehicleListCreateAPIView(APIView):
    permission_classes = [IsCustomer]

    def get(self, request):
        from accounts.models import CustomerVehicle
        from workshop.services import serialize_customer_vehicle

        vehicles = CustomerVehicle.objects.filter(owner=request.user)
        return Response({'vehicles': [serialize_customer_vehicle(v) for v in vehicles]})

    def post(self, request):
        from accounts.models import CustomerVehicle
        from workshop.services import serialize_customer_vehicle, sync_customer_vehicle_links

        vehicle = CustomerVehicle.objects.create(
            owner=request.user,
            plate=(request.data.get('plate') or '').strip(),
            brand=(request.data.get('brand') or '').strip(),
            model=(request.data.get('model') or '').strip(),
            year=int(request.data.get('year') or 1400),
            fuel_type=request.data.get('fuel_type', CustomerVehicle.FUEL_PETROL),
            current_km=int(request.data.get('current_km') or 0),
            color=(request.data.get('color') or '').strip(),
            notes=(request.data.get('notes') or '').strip(),
            is_primary=bool(request.data.get('is_primary', False)),
        )
        sync_customer_vehicle_links(request.user)
        return Response(serialize_customer_vehicle(vehicle), status=201)


class CustomerVehicleDetailAPIView(APIView):
    permission_classes = [IsCustomer]

    def patch(self, request, pk):
        from accounts.models import CustomerVehicle
        from workshop.services import serialize_customer_vehicle, sync_customer_vehicle_links

        try:
            vehicle = CustomerVehicle.objects.get(pk=pk, owner=request.user)
        except CustomerVehicle.DoesNotExist:
            return Response({'error': 'خودرو یافت نشد.'}, status=404)

        if 'current_km' in request.data:
            try:
                vehicle.current_km = max(0, int(request.data['current_km']))
            except (TypeError, ValueError):
                return Response({'error': 'کیلومتر نامعتبر است.'}, status=400)

        for field in ('plate', 'brand', 'model', 'color', 'notes'):
            if field in request.data:
                setattr(vehicle, field, (request.data.get(field) or '').strip())

        if 'year' in request.data:
            vehicle.year = int(request.data.get('year') or vehicle.year)
        if 'fuel_type' in request.data:
            vehicle.fuel_type = request.data['fuel_type']
        if 'is_primary' in request.data:
            vehicle.is_primary = bool(request.data['is_primary'])

        vehicle.save()
        sync_customer_vehicle_links(request.user)
        return Response(serialize_customer_vehicle(vehicle))


class CustomerServiceBookAPIView(APIView):
    permission_classes = [IsCustomer]

    def get(self, request):
        from workshop.services import get_customer_service_book

        return Response({'entries': get_customer_service_book(request.user)})


class CustomerAppointmentsAPIView(APIView):
    permission_classes = [IsCustomer]

    def get(self, request):
        from workshop.models import WorkshopAppointment
        from workshop.services import serialize_appointment

        appointments = WorkshopAppointment.objects.filter(
            customer=request.user,
        ).select_related('workshop', 'customer_vehicle')[:50]
        return Response({'appointments': [serialize_appointment(a) for a in appointments]})

    def post(self, request):
        from workshop.models import Workshop
        from workshop.services import create_customer_appointment, serialize_appointment

        try:
            workshop = Workshop.objects.get(pk=request.data.get('workshop_id'))
        except (Workshop.DoesNotExist, TypeError, ValueError):
            return Response({'error': 'کارگاه یافت نشد.'}, status=404)

        appointment, error = create_customer_appointment(request.user, workshop, request.data)
        if error:
            return Response({'error': error}, status=400)
        return Response(serialize_appointment(appointment), status=201)


class CustomerAppointmentCancelAPIView(APIView):
    permission_classes = [IsCustomer]

    def post(self, request, pk):
        from workshop.models import WorkshopAppointment
        from workshop.services import serialize_appointment
        from workshop.sms_services import build_appointment_message, send_workshop_sms

        try:
            appointment = WorkshopAppointment.objects.select_related('workshop').get(
                pk=pk, customer=request.user,
            )
        except WorkshopAppointment.DoesNotExist:
            return Response({'error': 'نوبت یافت نشد.'}, status=404)

        if appointment.status not in (
            WorkshopAppointment.STATUS_PENDING,
            WorkshopAppointment.STATUS_CONFIRMED,
        ):
            return Response({'error': 'این نوبت قابل لغو نیست.'}, status=400)

        appointment.status = WorkshopAppointment.STATUS_CANCELLED
        appointment.save(update_fields=['status', 'updated_at'])

        owner_phone = appointment.workshop.owner.phone if appointment.workshop.owner else appointment.workshop.phone
        if owner_phone:
            message = (
                f'همراه مکانیک — لغو نوبت\n'
                f'مشتری: {request.user.first_name or request.user.phone}\n'
                f'تاریخ: {appointment.preferred_date}'
            )
            send_workshop_sms(appointment.workshop, owner_phone, message, subject='mh_appointment_cancelled')

        return Response(serialize_appointment(appointment))


class WorkshopVehicleListCreateAPIView(APIView):
    permission_classes = [IsWorkshopOwner]

    def get(self, request):
        from workshop.models import Vehicle
        from workshop.services import get_user_workshop, ensure_workshop_for_owner, serialize_workshop_vehicle

        workshop = get_user_workshop(request.user) or ensure_workshop_for_owner(request.user)
        vehicles = Vehicle.objects.filter(customer__workshop=workshop).select_related(
            'customer', 'customer_vehicle',
        ).prefetch_related('service_plans')
        return Response({'vehicles': [serialize_workshop_vehicle(v) for v in vehicles]})

    def post(self, request):
        from workshop.models import Vehicle, WorkshopCustomer
        from workshop.services import get_user_workshop, ensure_workshop_for_owner, save_workshop_vehicle, serialize_workshop_vehicle
        from workshop.forms import VehicleForm

        workshop = get_user_workshop(request.user) or ensure_workshop_for_owner(request.user)
        try:
            customer = workshop.customers.get(pk=request.data.get('customer_id'))
        except (WorkshopCustomer.DoesNotExist, TypeError, ValueError):
            return Response({'error': 'مشتری یافت نشد.'}, status=404)

        form = VehicleForm(workshop, data={
            'customer': customer.pk,
            'plate': request.data.get('plate', ''),
            'brand': request.data.get('brand', ''),
            'model': request.data.get('model', ''),
            'year': request.data.get('year', 1400),
            'current_km': request.data.get('current_km', 0),
        })
        if not form.is_valid():
            return Response({'error': form.errors}, status=400)
        vehicle = save_workshop_vehicle(workshop, form)
        return Response(serialize_workshop_vehicle(vehicle), status=201)


class WorkshopVehicleServicesAPIView(APIView):
    permission_classes = [IsWorkshopOwner]

    def get(self, request, vehicle_id):
        from workshop.models import Vehicle
        from workshop.services import get_user_workshop, ensure_workshop_for_owner, serialize_workshop_vehicle

        workshop = get_user_workshop(request.user) or ensure_workshop_for_owner(request.user)
        try:
            vehicle = Vehicle.objects.filter(customer__workshop=workshop).select_related(
                'customer', 'customer_vehicle',
            ).prefetch_related('service_plans').get(pk=vehicle_id)
        except Vehicle.DoesNotExist:
            return Response({'error': 'خودرو یافت نشد.'}, status=404)
        return Response(serialize_workshop_vehicle(vehicle))

    def post(self, request, vehicle_id):
        from django.db import transaction
        from workshop.models import Vehicle, VehicleServicePlan
        from workshop.services import get_user_workshop, ensure_workshop_for_owner, serialize_workshop_vehicle

        workshop = get_user_workshop(request.user) or ensure_workshop_for_owner(request.user)
        try:
            vehicle = Vehicle.objects.get(pk=vehicle_id, customer__workshop=workshop)
        except Vehicle.DoesNotExist:
            return Response({'error': 'خودرو یافت نشد.'}, status=404)

        plans = request.data.get('plans') or []
        with transaction.atomic():
            for row in plans:
                plan_id = row.get('id')
                if plan_id:
                    try:
                        plan = vehicle.service_plans.get(pk=plan_id)
                    except VehicleServicePlan.DoesNotExist:
                        continue
                else:
                    plan = VehicleServicePlan(vehicle=vehicle)
                plan.service_type = row.get('service_type', VehicleServicePlan.SERVICE_OIL)
                plan.custom_title = row.get('custom_title', '')
                plan.interval_km = row.get('interval_km') or None
                plan.interval_months = row.get('interval_months') or None
                plan.last_service_km = row.get('last_service_km') or None
                plan.notes = row.get('notes', '')
                plan.is_active = row.get('is_active', True)
                if row.get('delete'):
                    if plan.pk:
                        plan.delete()
                    continue
                plan.save()

        vehicle.refresh_from_db()
        return Response(serialize_workshop_vehicle(vehicle))


class WorkshopRemindersAPIView(APIView):
    permission_classes = [IsWorkshopOwner]

    def get(self, request):
        from workshop.models import ServiceReminder
        from workshop.services import get_user_workshop, ensure_workshop_for_owner, serialize_reminder, parse_jalali_date

        workshop = get_user_workshop(request.user) or ensure_workshop_for_owner(request.user)
        reminders = workshop.reminders.select_related('customer', 'vehicle').order_by('due_date', 'due_km')
        return Response({'reminders': [serialize_reminder(r) for r in reminders]})

    def post(self, request):
        from workshop.models import ServiceReminder, WorkshopCustomer, Vehicle
        from workshop.services import get_user_workshop, ensure_workshop_for_owner, serialize_reminder, parse_jalali_date

        workshop = get_user_workshop(request.user) or ensure_workshop_for_owner(request.user)
        title = (request.data.get('title') or '').strip()
        if not title:
            return Response({'error': 'عنوان یادآور الزامی است.'}, status=400)

        customer = None
        vehicle = None
        customer_id = request.data.get('customer_id')
        vehicle_id = request.data.get('vehicle_id')
        if customer_id:
            customer = workshop.customers.filter(pk=customer_id).first()
        if vehicle_id:
            vehicle = Vehicle.objects.filter(pk=vehicle_id, customer__workshop=workshop).first()

        reminder = ServiceReminder.objects.create(
            workshop=workshop,
            customer=customer,
            vehicle=vehicle,
            title=title,
            due_date=parse_jalali_date(request.data.get('due_date')),
            due_km=request.data.get('due_km') or None,
        )
        return Response(serialize_reminder(reminder), status=201)


class WorkshopRemindersDetailAPIView(APIView):
    permission_classes = [IsWorkshopOwner]

    def patch(self, request, pk):
        from workshop.models import ServiceReminder
        from workshop.services import get_user_workshop, ensure_workshop_for_owner, serialize_reminder, parse_jalali_date

        workshop = get_user_workshop(request.user) or ensure_workshop_for_owner(request.user)
        try:
            reminder = workshop.reminders.get(pk=pk)
        except ServiceReminder.DoesNotExist:
            return Response({'error': 'یادآور یافت نشد.'}, status=404)

        if 'is_completed' in request.data:
            reminder.is_completed = bool(request.data['is_completed'])
        if 'title' in request.data:
            reminder.title = (request.data.get('title') or '').strip()
        if 'due_date' in request.data:
            reminder.due_date = parse_jalali_date(request.data.get('due_date'))
        if 'due_km' in request.data:
            reminder.due_km = request.data.get('due_km') or None
        reminder.save()
        return Response(serialize_reminder(reminder))


class WorkshopAppointmentsAPIView(APIView):
    permission_classes = [IsWorkshopOwner]

    def get(self, request):
        from workshop.models import WorkshopAppointment
        from workshop.services import get_user_workshop, ensure_workshop_for_owner, serialize_appointment

        workshop = get_user_workshop(request.user) or ensure_workshop_for_owner(request.user)
        appointments = WorkshopAppointment.objects.filter(
            workshop=workshop,
        ).select_related('customer', 'customer_vehicle', 'workshop')[:50]
        return Response({'appointments': [serialize_appointment(a) for a in appointments]})


class WorkshopAppointmentStatusAPIView(APIView):
    permission_classes = [IsWorkshopOwner]

    def patch(self, request, pk):
        from workshop.services import (
            get_user_workshop, ensure_workshop_for_owner,
            update_appointment_status, serialize_appointment,
        )

        workshop = get_user_workshop(request.user) or ensure_workshop_for_owner(request.user)
        appointment, error = update_appointment_status(
            workshop,
            pk,
            request.data.get('status'),
            workshop_notes=request.data.get('workshop_notes', ''),
        )
        if error:
            return Response({'error': error}, status=400)
        return Response(serialize_appointment(appointment))


class GpsProductsAPIView(APIView):
    permission_classes = [IsMhToolsUser]

    def get(self, request):
        from tracking.models import GpsProduct
        from tracking.services import ensure_gps_products, serialize_product

        ensure_gps_products()
        products = GpsProduct.objects.filter(is_active=True)
        return Response([serialize_product(p) for p in products])


class GpsOrdersAPIView(APIView):
    permission_classes = [IsMhToolsUser]

    def get(self, request):
        from tracking.models import GpsOrder
        from tracking.services import serialize_order

        orders = GpsOrder.objects.filter(user=request.user).select_related(
            'product', 'customer_vehicle', 'workshop_vehicle',
        )
        return Response([serialize_order(o) for o in orders])

    def post(self, request):
        from tracking.models import GpsProduct
        from tracking.services import ensure_gps_products, create_gps_order, serialize_order

        ensure_gps_products()
        try:
            product = GpsProduct.objects.get(pk=request.data.get('product_id'), is_active=True)
        except (GpsProduct.DoesNotExist, TypeError, ValueError):
            return Response({'error': 'محصول یافت نشد.'}, status=404)

        customer_vehicle = None
        workshop_vehicle = None
        vehicle_choice = request.data.get('vehicle_choice') or ''
        if vehicle_choice:
            prefix, pk = str(vehicle_choice).split(':', 1)
            if prefix == 'c':
                from accounts.models import CustomerVehicle
                customer_vehicle = CustomerVehicle.objects.filter(owner=request.user, pk=pk).first()
            elif prefix == 'w':
                from workshop.models import Vehicle
                from workshop.services import get_user_workshop
                workshop = get_user_workshop(request.user)
                if workshop:
                    workshop_vehicle = Vehicle.objects.filter(customer__workshop=workshop, pk=pk).first()

        quantity = request.data.get('quantity', 1)
        try:
            quantity = max(1, min(10, int(quantity)))
        except (TypeError, ValueError):
            quantity = 1

        order = create_gps_order(request.user, product, {
            'quantity': quantity,
            'contact_name': request.data.get('contact_name', ''),
            'contact_phone': request.data.get('contact_phone', ''),
            'delivery_address': request.data.get('delivery_address', ''),
            'notes': request.data.get('notes', ''),
            'customer_vehicle': customer_vehicle,
            'workshop_vehicle': workshop_vehicle,
        })
        return Response(serialize_order(order), status=201)


class GpsDevicesAPIView(APIView):
    permission_classes = [IsMhToolsUser]

    def get(self, request):
        from tracking.models import GpsDevice
        from tracking.services import serialize_device

        devices = GpsDevice.objects.filter(owner=request.user).select_related(
            'product', 'customer_vehicle', 'workshop_vehicle',
        )
        return Response([serialize_device(d) for d in devices])


class GpsIngestAPIView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        from django.conf import settings
        from tracking.models import GpsDevice
        from tracking.services import ingest_telemetry

        device_token = request.headers.get('X-Device-Token') or request.data.get('device_token')
        if not device_token:
            return Response({'error': 'توکن دستگاه الزامی است.'}, status=401)

        ingest_secret = getattr(settings, 'GPS_INGEST_SECRET', '')
        if ingest_secret:
            header_secret = request.headers.get('X-Ingest-Secret') or request.data.get('ingest_secret')
            if header_secret != ingest_secret:
                return Response({'error': 'دسترسی غیرمجاز.'}, status=403)

        try:
            device = GpsDevice.objects.get(api_token=device_token, status__in=[
                GpsDevice.STATUS_PENDING, GpsDevice.STATUS_ACTIVE,
            ])
        except GpsDevice.DoesNotExist:
            return Response({'error': 'دستگاه یافت نشد.'}, status=404)

        point, error = ingest_telemetry(device, request.data)
        if error:
            return Response({'error': error}, status=400)
        return Response({
            'ok': True,
            'telemetry_id': point.pk,
            'device_id': device.pk,
            'last_seen_at': device.last_seen_at.isoformat() if device.last_seen_at else None,
        })


class WorkshopSmsQuotaAPIView(APIView):
    permission_classes = [IsWorkshopOwner]

    def get(self, request):
        from workshop.services import get_user_workshop, ensure_workshop_for_owner
        from workshop.sms_services import (
            get_sms_quota_status, get_sms_templates_for_ui, get_customer_app_url,
            get_sms_plans, serialize_subscription,
        )

        workshop = get_user_workshop(request.user) or ensure_workshop_for_owner(request.user)
        if not workshop:
            return Response({'error': 'کارگاه یافت نشد.'}, status=404)

        segments = [
            {'id': s.pk, 'name': s.name, 'color': s.color, 'customer_count': s.customers.filter(is_active=True).count()}
            for s in workshop.customer_segments.all()
        ]
        return Response({
            'quota': get_sms_quota_status(workshop),
            'templates': get_sms_templates_for_ui(),
            'customer_app_url': get_customer_app_url(workshop, request=request),
            'active_customers_count': workshop.customers.filter(is_active=True).count(),
            'plans': get_sms_plans(),
            'subscription': serialize_subscription(getattr(workshop, 'sms_subscription', None)),
            'customer_segments': segments,
        })


class WorkshopSmsConfigAPIView(APIView):
    permission_classes = [IsWorkshopOwner]

    def get(self, request):
        from workshop.services import get_user_workshop, ensure_workshop_for_owner
        from workshop.sms_services import get_sms_plans, serialize_subscription, get_sms_quota_status

        workshop = get_user_workshop(request.user) or ensure_workshop_for_owner(request.user)
        if not workshop:
            return Response({'error': 'کارگاه یافت نشد.'}, status=404)
        return Response({
            'plans': get_sms_plans(),
            'subscription': serialize_subscription(getattr(workshop, 'sms_subscription', None)),
            'quota': get_sms_quota_status(workshop),
        })

    def post(self, request):
        from workshop.services import get_user_workshop, ensure_workshop_for_owner
        from workshop.sms_services import request_sms_subscription, serialize_subscription

        workshop = get_user_workshop(request.user) or ensure_workshop_for_owner(request.user)
        if not workshop:
            return Response({'error': 'کارگاه یافت نشد.'}, status=404)

        plan_id = (request.data.get('plan_id') or '').strip()
        if not plan_id:
            return Response({'error': 'شناسه پلن الزامی است.'}, status=400)

        subscription, error = request_sms_subscription(workshop, plan_id)
        if error and not subscription:
            return Response({'error': error}, status=400)
        payload = {'subscription': serialize_subscription(subscription)}
        if error:
            payload['message'] = error
        else:
            payload['message'] = 'درخواست اشتراک ثبت شد.'
        return Response(payload)


class WorkshopSmsSendAPIView(APIView):
    permission_classes = [IsWorkshopOwner]

    def post(self, request):
        from workshop.models import WorkshopCustomer
        from workshop.services import get_user_workshop, ensure_workshop_for_owner
        from workshop.sms_services import send_sms_campaign, SMS_TEMPLATES

        workshop = get_user_workshop(request.user) or ensure_workshop_for_owner(request.user)
        if not workshop:
            return Response({'error': 'کارگاه یافت نشد.'}, status=404)

        template_key = request.data.get('template', 'app_promo')
        if template_key not in SMS_TEMPLATES:
            return Response({'error': 'قالب پیام نامعتبر است.'}, status=400)

        custom_message = (request.data.get('custom_message') or '').strip()
        if template_key == 'custom' and not custom_message:
            return Response({'error': 'متن پیام الزامی است.'}, status=400)

        send_to_all = bool(request.data.get('send_to_all'))
        segment_id = request.data.get('segment_id')
        customer_ids = request.data.get('customer_ids') or []

        if send_to_all:
            customers = list(workshop.customers.filter(is_active=True))
        elif segment_id:
            customers = list(
                workshop.customers.filter(is_active=True, segments__pk=segment_id).distinct()
            )
        else:
            if not customer_ids:
                return Response({'error': 'حداقل یک مشتری یا دسته انتخاب کنید.'}, status=400)
            customers = list(
                WorkshopCustomer.objects.filter(
                    workshop=workshop, pk__in=customer_ids, is_active=True,
                )
            )

        result = send_sms_campaign(
            workshop, customers, template_key,
            custom_message=custom_message, request=request,
        )
        return Response(result)


class WorkshopCustomerSegmentsAPIView(APIView):
    permission_classes = [IsWorkshopOwner]

    def get(self, request):
        from workshop.services import get_user_workshop, ensure_workshop_for_owner

        workshop = get_user_workshop(request.user) or ensure_workshop_for_owner(request.user)
        if not workshop:
            return Response({'error': 'کارگاه یافت نشد.'}, status=404)
        segments = [
            {
                'id': s.pk,
                'name': s.name,
                'description': s.description,
                'color': s.color,
                'customer_count': s.customers.filter(is_active=True).count(),
            }
            for s in workshop.customer_segments.all()
        ]
        return Response({'segments': segments})

    def post(self, request):
        from workshop.models import WorkshopCustomerSegment
        from workshop.services import get_user_workshop, ensure_workshop_for_owner

        workshop = get_user_workshop(request.user) or ensure_workshop_for_owner(request.user)
        if not workshop:
            return Response({'error': 'کارگاه یافت نشد.'}, status=404)
        name = (request.data.get('name') or '').strip()
        if not name:
            return Response({'error': 'نام دسته الزامی است.'}, status=400)
        segment = WorkshopCustomerSegment.objects.create(
            workshop=workshop,
            name=name,
            description=(request.data.get('description') or '').strip(),
            color=request.data.get('color') or '#2563eb',
        )
        return Response({
            'id': segment.pk,
            'name': segment.name,
            'description': segment.description,
            'color': segment.color,
            'customer_count': 0,
        }, status=201)


class WorkshopSettingsAPIView(APIView):
    permission_classes = [IsWorkshopOwner]

    def get(self, request):
        from workshop.models import BusinessCategory
        from workshop.services import (
            get_user_workshop,
            ensure_workshop_for_owner,
            serialize_workshop_settings,
            serialize_business_category,
            get_listing_status,
            get_active_business_categories,
        )

        workshop = get_user_workshop(request.user) or ensure_workshop_for_owner(request.user)
        categories = [serialize_business_category(c) for c in get_active_business_categories()]
        return Response({
            'workshop': serialize_workshop_settings(workshop) if workshop else None,
            'listing_status': get_listing_status(workshop) if workshop else None,
            'categories': categories,
        })

    def patch(self, request):
        from workshop.models import BusinessCategory
        from workshop.services import (
            get_user_workshop,
            ensure_workshop_for_owner,
            serialize_workshop_settings,
            get_listing_status,
            sync_workshop_legacy_service_type,
        )

        workshop = get_user_workshop(request.user) or ensure_workshop_for_owner(request.user)
        if not workshop:
            return Response({'error': 'کارگاه یافت نشد.'}, status=404)

        for field in ('name', 'phone', 'address', 'working_hours'):
            if field in request.data:
                setattr(workshop, field, (request.data.get(field) or '').strip())

        category_ids = request.data.get('category_ids')
        if category_ids is not None:
            ids = [int(pk) for pk in category_ids if str(pk).isdigit()]
            workshop.categories.set(
                BusinessCategory.objects.filter(pk__in=ids, is_active=True),
            )

        workshop.save()
        sync_workshop_legacy_service_type(workshop)
        return Response({
            'workshop': serialize_workshop_settings(workshop),
            'listing_status': get_listing_status(workshop),
        })


class WorkshopInvoicePdfAPIView(APIView):
    permission_classes = [IsWorkshopOwner]

    def get(self, request, pk):
        from django.http import HttpResponse
        from workshop.models import Invoice
        from workshop.services import get_user_workshop, ensure_workshop_for_owner
        from workshop.invoice_pdf_services import build_invoice_pdf

        workshop = get_user_workshop(request.user) or ensure_workshop_for_owner(request.user)
        if not workshop:
            return Response({'error': 'کارگاه یافت نشد.'}, status=404)

        try:
            invoice = Invoice.objects.select_related(
                'customer', 'vehicle', 'workshop',
            ).prefetch_related('items').get(pk=pk, workshop=workshop)
        except Invoice.DoesNotExist:
            return Response({'error': 'فاکتور یافت نشد.'}, status=404)

        pdf_bytes = build_invoice_pdf(invoice)
        response = HttpResponse(pdf_bytes, content_type='application/pdf')
        response['Content-Disposition'] = f'inline; filename="invoice-{invoice.invoice_number}.pdf"'
        return response


class FCMRegisterAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        from notifications.fcm_service import register_device_token

        token = request.data.get('token')
        platform = request.data.get('platform', 'android')
        device_name = request.data.get('device_name', '')
        device, error = register_device_token(
            request.user,
            token,
            platform=platform,
            device_name=device_name,
        )
        if error:
            return Response({'error': error}, status=400)
        return Response({
            'ok': True,
            'id': device.pk,
            'platform': device.platform,
        })

    def delete(self, request):
        from notifications.fcm_service import unregister_device_token

        token = request.data.get('token')
        if not token:
            return Response({'error': 'توکن الزامی است.'}, status=400)
        unregister_device_token(request.user, token)
        return Response({'ok': True})


def _workshop_quick_links():
    return [
        {'slug': 'tools', 'title': 'ابزار فنی', 'icon': 'tools', 'status': 'live', 'route': '/tools'},
        {'slug': 'parts-markup', 'title': 'قیمت قطعه', 'icon': 'markup', 'status': 'live', 'route': '/tools/parts-markup'},
        {'slug': 'labor-cost', 'title': 'اجرت فاکتور', 'icon': 'invoice', 'status': 'live', 'route': '/tools/labor-cost'},
        {'slug': 'obd-codes', 'title': 'کد خطا', 'icon': 'obd', 'status': 'live', 'route': '/tools/obd-codes'},
        {'slug': 'customers', 'title': 'مشتریان', 'icon': 'users', 'status': 'live', 'route': '/workshop/customers'},
        {'slug': 'invoices', 'title': 'فاکتورها', 'icon': 'invoice', 'status': 'live', 'route': '/workshop/invoices'},
        {'slug': 'invoice-add', 'title': 'فاکتور جدید', 'icon': 'invoice', 'status': 'live', 'route': '/workshop/invoices/new'},
        {'slug': 'vehicles', 'title': 'خودروها', 'icon': 'car', 'status': 'live', 'route': '/workshop/vehicles'},
        {'slug': 'reminders', 'title': 'یادآورها', 'icon': 'bell', 'status': 'live', 'route': '/workshop/reminders'},
        {'slug': 'sms', 'title': 'پیامک مشتریان', 'icon': 'sms', 'status': 'live', 'route': '/workshop/sms'},
        {'slug': 'appointments', 'title': 'نوبت‌ها', 'icon': 'calendar', 'status': 'live', 'route': '/workshop/appointments'},
        {'slug': 'accounting', 'title': 'حسابداری', 'icon': 'chart', 'status': 'live', 'route': '/workshop/accounting'},
        {'slug': 'settings', 'title': 'تنظیمات', 'icon': 'settings', 'status': 'live', 'route': '/workshop/settings'},
    ]
