from django.shortcuts import render
from django.views import generic
from django.urls import reverse_lazy
from django.http import HttpResponseRedirect, HttpResponse, JsonResponse
from django.contrib.messages.views import SuccessMessageMixin
from django.contrib.auth.mixins import LoginRequiredMixin
from main.utils import convert_to_gregorian
from django.db.models import Max, F, Value, Q
from django.db.models import OuterRef, Subquery
from django.db.models.functions import Coalesce, Greatest
from .models import *
from .filters import *
from .forms import *
import io, csv
from django.contrib import messages
from accounts.models import User
from accounts.mixins import CrmAccessMixin
import jdatetime as basejdatetime
from django.http import JsonResponse
import jdatetime



# ------------------------ lines -----------------------------
class LineView(LoginRequiredMixin, CrmAccessMixin, generic.ListView):
    template_name = 'crm/lines/lines.html'
    context_object_name = 'lines'
    model = Line
    
    def get_paginate_by(self, queryset):
        paginate_by = self.request.GET.get('paginate_by', None)
        if paginate_by and 0 < int(paginate_by) <= 100:
            return paginate_by
        return 10

    def get_context_data(self, **kwargs) -> dict[str]:
        context = super().get_context_data(**kwargs)
        context["object_name_fa"] = 'لاین'
        context["object_name_fa_plural"] = 'لاین‌ها'
        context['objects_count'] = self.get_queryset().count()
        return context

    def get_queryset(self):
        qs = super().get_queryset()
        user_org = getattr(self.request.user, 'org', None)
        if user_org:
            qs = qs.filter(org=user_org)
        elif not self.request.user.is_superuser:
            return qs.none()

        search = self.request.GET.get('search', None)

        if search:
            qs = qs.filter(title__icontains=search)
        return qs


class LineCreateView(LoginRequiredMixin, CrmAccessMixin, SuccessMessageMixin, generic.CreateView):
    template_name = 'crm/lines/lines.html'
    model = Line
    form_class = LineForm
    success_message = 'لاین جدید ایجاد گردید'
    success_url = reverse_lazy('crm:lines')

    def form_valid(self, form):
        if getattr(self.request.user, 'org', None):
            form.instance.org = self.request.user.org
        return super().form_valid(form)


class LineUpdateView(LoginRequiredMixin, CrmAccessMixin, SuccessMessageMixin, generic.UpdateView):
    template_name = 'crm/lines/lines.html'
    model = Line
    fields = ('title', 'category')
    success_message = 'لاین به‌روزرسانی گردید'
    success_url = reverse_lazy('crm:lines')

    def get_queryset(self):
        qs = super().get_queryset()
        user_org = getattr(self.request.user, 'org', None)
        if user_org:
            return qs.filter(org=user_org)
        return qs.none() if not self.request.user.is_superuser else qs


class LineDeleteView(LoginRequiredMixin, CrmAccessMixin, SuccessMessageMixin, generic.DeleteView):
    template_name = 'crm/lines/lines.html'
    model = Line
    success_message = 'لاین حذف گردید'
    success_url = reverse_lazy('crm:lines')

    def get_queryset(self):
        qs = super().get_queryset()
        user_org = getattr(self.request.user, 'org', None)
        if user_org:
            return qs.filter(org=user_org)
        return qs.none() if not self.request.user.is_superuser else qs


# ------------------------ Products ---------------------------
class ProductView(LoginRequiredMixin, CrmAccessMixin, generic.ListView):
    template_name = 'crm/products/products.html'
    context_object_name = 'products'
    model = Product
    
    def get_paginate_by(self, queryset):
        paginate_by = self.request.GET.get('paginate_by', None)
        if paginate_by and 0 < int(paginate_by) <= 100:
            return paginate_by
        return 10

    def get_context_data(self, **kwargs) -> dict[str]:
        context = super().get_context_data(**kwargs)
        context["object_name_fa"] = 'محصول'
        context["object_name_fa_plural"] = 'محصولات'
        user_org = getattr(self.request.user, 'org', None)
        context["lines"] = Line.objects.filter(org=user_org) if user_org else Line.objects.none()
        context['objects_count'] = self.get_queryset().count()
        return context

    def get_queryset(self):
        qs = super().get_queryset()
        search = self.request.GET.get('search', None)
        user_org = getattr(self.request.user, 'org', None)
        if user_org:
            qs = qs.filter(org=user_org)
        elif not self.request.user.is_superuser:
            return qs.none()

        if search:
            qs = qs.filter(title__icontains=search)
        return qs


class ProductCreateView(LoginRequiredMixin, CrmAccessMixin, SuccessMessageMixin, generic.CreateView):
    template_name = 'crm/products/products.html'
    model = Product
    form_class = ProductForm
    success_message = 'محصول ایجاد گردید'
    success_url = reverse_lazy('crm:products')

    def form_valid(self, form):
        if getattr(self.request.user, 'org', None):
            form.instance.org = self.request.user.org
        return super().form_valid(form)


class ProductUpdateView(LoginRequiredMixin, CrmAccessMixin, SuccessMessageMixin, generic.UpdateView):
    template_name = 'crm/products/products.html'
    model = Product
    form_class = ProductForm
    success_message = 'محصول به‌روزرسانی گردید'
    success_url = reverse_lazy('crm:products')

    def get_queryset(self):
        qs = super().get_queryset()
        user_org = getattr(self.request.user, 'org', None)
        if user_org:
            return qs.filter(org=user_org)
        return qs.none() if not self.request.user.is_superuser else qs


class ProductDeleteView(LoginRequiredMixin, CrmAccessMixin, SuccessMessageMixin, generic.DeleteView):
    template_name = 'crm/products/products.html'
    model = Product
    success_message = 'محصول حذف گردید'
    success_url = reverse_lazy('crm:products')

    def get_queryset(self):
        qs = super().get_queryset()
        user_org = getattr(self.request.user, 'org', None)
        if user_org:
            return qs.filter(org=user_org)
        return qs.none() if not self.request.user.is_superuser else qs
    

# ------------------------- Lead ------------------------------
class LeadView(LoginRequiredMixin, CrmAccessMixin, generic.ListView):
    model = Lead
    template_name = 'crm/leads/leads.html'
    context_object_name = 'leads'
    paginate_by = 10

    def get_queryset(self):
        user_org = getattr(self.request.user, 'org', None)
        queryset = super().get_queryset()
        if user_org:
            queryset = queryset.filter(org=user_org)
        elif not self.request.user.is_superuser:
            return queryset.none()

        queryset = queryset.annotate(
            latest_activity_date=Max('activities__created_at'),
            effective_date=Greatest(
                Coalesce(F('latest_activity_date'), F('created_at')),
                F('created_at')
            ),
        ).order_by(
            '-effective_date',
            '-created_at'
        )

        
        # Filter by status
        status = self.request.GET.get('status')
        if status:
            queryset = queryset.filter(status=status)
            
        # Filter by assigned_to
        assigned_to = self.request.GET.get('assigned_to')
        if assigned_to:
            queryset = queryset.filter(assigned_to_id=assigned_to)
            
        # Filter by date range
        date_from = self.request.GET.get('date_from')
        date_to = self.request.GET.get('date_to')
        
        if date_from:
            try:
                year, month, day = map(int, date_from.split('/'))
                from_date = basejdatetime.date(year, month, day).togregorian()
                queryset = queryset.filter(request_date__gte=from_date)
            except (ValueError, TypeError):
                pass
                
        if date_to:
            try:
                year, month, day = map(int, date_to.split('/'))
                to_date = basejdatetime.date(year, month, day).togregorian()
                queryset = queryset.filter(request_date__lte=to_date)
            except (ValueError, TypeError):
                pass
        
        search = self.request.GET.get('search')
        if search:
            queryset = queryset.filter(Q(customer_name__icontains=search) | Q(company_name__icontains=search) | Q(phone__icontains=search) | Q(email__icontains=search))
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["object_name_fa"] = 'سرنخ'
        context["object_name_fa_plural"] = 'سرنخ‌ها'
        context['objects_count'] = self.get_queryset().count()
        user_org = getattr(self.request.user, 'org', None)
        if user_org:
            context['all_lines'] = Line.objects.filter(org=user_org)
            context['products'] = Product.objects.filter(org=user_org)
        else:
            context['all_lines'] = Line.objects.none()
            context['products'] = Product.objects.none()
        context['users'] = User.objects.filter(org=self.request.user.org)
        context['STATUS_CHOICES'] = Lead.STATUS_CHOICES
        return context



class LeadCreateView(LoginRequiredMixin, CrmAccessMixin, SuccessMessageMixin, generic.CreateView):
    model = Lead
    template_name = 'crm/leads/leads.html'
    success_message = 'سرنخ جدید با موفقیت ثبت گردید'

    def get_success_url(self):
        return self.request.META.get('HTTP_REFERER') 
    
    def parse_date(self, date_str):
        """Parses a date string in 'YYYY/MM/DD' format to a datetime object."""
        year, month, day = map(int, date_str.split('/'))
        return basejdatetime.date(year, month, day).togregorian()

    def post(self, request, *args, **kwargs):
        user_org = getattr(request.user, 'org', None)
        if not user_org and not request.user.is_superuser:
            messages.error(request, 'سازمان کاربر مشخص نیست.')
            return HttpResponseRedirect(self.get_success_url())

        customer_name = request.POST.get('customer_name')
        company_name = request.POST.get('company_name')
        phone = request.POST.get('phone')
        email = request.POST.get('email')
        introduction = request.POST.get('introduction')
        status = request.POST.get('status')
        assigned_to_id = request.POST.get('assigned_to')
        request_date = request.POST.get('request_date')
        lines = request.POST.getlist('lines')
        products = request.POST.getlist('products')
        description = request.POST.get('description')

        lead = Lead(
            customer_name=customer_name,
            company_name=company_name,
            phone=phone,
            email=email,
            introduction=introduction,
            status=status,
            assigned_to_id=assigned_to_id,
            created_by=request.user,
            description=description,
            org=user_org,
        )

        if request_date:
            try:
                lead.request_date = self.parse_date(request_date)
            except ValueError:
                messages.error(request, 'لطفا یک تاریخ معتبر وارد کنید')
                return HttpResponseRedirect(self.get_success_url())

        lead.save()

        if lines:
            allowed_lines = Line.objects.filter(org=user_org, pk__in=lines)
            lead.lines.set(allowed_lines)
        if products:
            allowed_products = Product.objects.filter(org=user_org, pk__in=products)
            lead.products.set(allowed_products)

        messages.success(request, self.success_message)

        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'success': True, 'message': self.success_message})
        return HttpResponseRedirect(self.get_success_url())



class LeadUpdateView(LoginRequiredMixin, CrmAccessMixin, SuccessMessageMixin, generic.UpdateView):
    model = Lead
    template_name = 'crm/leads/activities.html'
    success_message = 'تغییرات ثبت گردید'

    def parse_date(self, date_str):
        """Parses a date string in 'YYYY/MM/DD' format to a datetime object."""
        year, month, day = map(int, date_str.split('/'))
        return basejdatetime.date(year, month, day).togregorian()

    def get_success_url(self):
        return self.request.META.get('HTTP_REFERER', reverse_lazy('crm:leads'))

    def get_queryset(self):
        qs = super().get_queryset()
        user_org = getattr(self.request.user, 'org', None)
        if user_org:
            return qs.filter(org=user_org)
        return qs.none() if not self.request.user.is_superuser else qs

    def post(self, request, *args, **kwargs):
        lead = self.get_object()
        user_org = getattr(self.request.user, 'org', None)
        customer_name = request.POST.get('customer_name')
        company_name = request.POST.get('company_name')
        phone = request.POST.get('phone')
        email = request.POST.get('email')
        introduction = request.POST.get('introduction')
        status = request.POST.get('status')
        assigned_to_id = request.POST.get('assigned_to')
        request_date = request.POST.get('request_date')
        lines = request.POST.getlist('lines')
        products = request.POST.getlist('products')
        description = request.POST.get('description')

        if customer_name:
            lead.customer_name = customer_name
        if company_name:
            lead.company_name = company_name
        if phone:
            lead.phone = phone
        if email:
            lead.email = email
        if introduction:
            lead.introduction = introduction
        if status:
            lead.status = status
        if assigned_to_id:
            lead.assigned_to_id = assigned_to_id
        if request_date:
            try:
                lead.request_date = self.parse_date(request_date)
            except ValueError:
                messages.error(request, 'لطفا یک تاریخ معتبر وارد کنید')
                return HttpResponseRedirect(self.get_success_url())

        if lines:
            if user_org:
                allowed_lines = Line.objects.filter(org=user_org, pk__in=lines)
                lead.lines.set(allowed_lines)
            else:
                lead.lines.set(lines)
        if products:
            if user_org:
                allowed_products = Product.objects.filter(org=user_org, pk__in=products)
                lead.products.set(allowed_products)
            else:
                lead.products.set(products)

        lead.description = description
        lead.save()
        messages.success(request, self.success_message)

        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'success': True, 'message': self.success_message})
        return HttpResponseRedirect(self.get_success_url())
    


class LeadDeleteView(LoginRequiredMixin,  CrmAccessMixin, SuccessMessageMixin, generic.DeleteView):
    model = Lead
    template_name = 'crm/leads/leads.html'
    success_message = 'سرنخ با موفقیت حذف گردید'

    def get_success_url(self):
        return self.request.META.get('HTTP_REFERER') 

    def get_queryset(self):
        qs = super().get_queryset()
        user_org = getattr(self.request.user, 'org', None)
        if user_org:
            return qs.filter(org=user_org)
        return qs.none() if not self.request.user.is_superuser else qs
    



class LeadDetailView(LoginRequiredMixin, CrmAccessMixin, SuccessMessageMixin, generic.DetailView):
    model = Lead
    template_name = 'crm/leads/activities.html'

    def get_context_data(self, **kwargs) -> dict[str]:
        context = super().get_context_data(**kwargs)
        user = self.request.user
        user_org = user.org
        context['users'] = User.objects.filter(org=user_org)
        context['all_lines'] = Line.objects.filter(org=user_org)
        context['products'] = Product.objects.filter(org=user_org)
        context['STATUS_CHOICES'] = Lead.STATUS_CHOICES
        context['object_name_fa'] = 'سرنخ'
        context['status_form'] = LeadStatusForm(instance=self.object)
        return context

    def get_queryset(self):
        qs = super().get_queryset()
        user_org = getattr(self.request.user, 'org', None)
        if user_org:
            return qs.filter(org=user_org)
        return qs.none() if not self.request.user.is_superuser else qs
    

class ActivityUpdateView(LoginRequiredMixin, CrmAccessMixin, SuccessMessageMixin, generic.UpdateView):
    model = Activity
    template_name = 'crm/leads/activities.html'
    fields = ('lead', 'assigned_to', 'description')
    success_message = 'تغییرات ثبت گردید'

    def get_success_url(self):
        return self.request.META.get('HTTP_REFERER')

    def get_queryset(self):
        qs = super().get_queryset()
        user_org = getattr(self.request.user, 'org', None)
        if user_org:
            return qs.filter(lead__org=user_org)
        return qs.none() if not self.request.user.is_superuser else qs
    
    def form_valid(self, form):
        date = self.request.POST.get('date', None)
        if date:
            date = date.split('/')
            year = int(date[0])
            month = int(date[1])
            day = int(date[2])
            date = jdatetime.date(year, month, day).togregorian()
            form.instance.date = date
        return super().form_valid(form)


class ActivityDeleteView(LoginRequiredMixin,  CrmAccessMixin, SuccessMessageMixin, generic.DeleteView):
    model = Activity
    template_name = 'crm/leads/activities.html'
    success_message = 'فعالیت با موفقیت حذف گردید'

    def get_success_url(self):
        # Get the success URL from the session, defaulting to home if not found
        return self.request.META.get('HTTP_REFERER') 

    def get_queryset(self):
        qs = super().get_queryset()
        user_org = getattr(self.request.user, 'org', None)
        if user_org:
            return qs.filter(lead__org=user_org)
        return qs.none() if not self.request.user.is_superuser else qs
    


class ActivityCreateView(LoginRequiredMixin, CrmAccessMixin, SuccessMessageMixin, generic.CreateView):
    model = Activity
    template_name = 'crm/leads/activities.html'
    fields = ('lead', 'assigned_to', 'description')
    success_message = 'فعالیت جدید با موفقیت ثبت گردید'

    def get_success_url(self):
        return self.request.META.get('HTTP_REFERER') 
    
    def form_valid(self, form):
        form.instance.created_by = self.request.user
        user_org = getattr(self.request.user, 'org', None)
        lead_id = self.request.POST.get('lead')
        if lead_id:
            if not user_org and not self.request.user.is_superuser:
                form.add_error('lead', 'سازمان کاربر مشخص نیست.')
                return super().form_invalid(form)

            lead_qs = Lead.objects.filter(pk=lead_id)
            if user_org:
                lead_qs = lead_qs.filter(org=user_org)
            lead = lead_qs.first()
            if not lead:
                form.add_error('lead', 'سرنخ نامعتبر است.')
                return super().form_invalid(form)

            form.instance.lead = lead
        date = self.request.POST.get('date')
        if date:
            try:
                year, month, day = map(int, date.split('/'))
                form.instance.date = jdatetime.date(year, month, day).togregorian()
            except ValueError:
                form.add_error('date', 'لطفا یک تاریخ معتبر وارد کنید')
                return super().form_invalid(form)
        else:
            form.instance.date = None
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['users'] = User.objects.filter(org=self.request.user.org)
        lead_id = self.request.POST.get('lead')
        if lead_id:
            user_org = getattr(self.request.user, 'org', None)
            lead_qs = Lead.objects.filter(pk=lead_id)
            if user_org:
                lead_qs = lead_qs.filter(org=user_org)
            context['object'] = lead_qs.first()
        context['STATUS_CHOICES'] = Lead.STATUS_CHOICES
        context['status_form'] = LeadStatusForm()
        return context


class AttachmentFileUploadView(generic.FormView):
    template_name = 'crm/leads/activities.html'
    form_class = AttachmentFileForm
    success_url = '.'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        activity_id = self.request.POST.get('activity')
        if activity_id:
            user_org = getattr(self.request.user, 'org', None)
            activity_qs = Activity.objects.filter(pk=activity_id)
            if user_org:
                activity_qs = activity_qs.filter(lead__org=user_org)
            activity = activity_qs.first()
            if not activity:
                return context
            context['object'] = activity.lead
            context['users'] = User.objects.filter(org=self.request.user.org)
            context['STATUS_CHOICES'] = Lead.STATUS_CHOICES
            context['status_form'] = LeadStatusForm()
        return context

    def form_valid(self, form):
        files = self.request.FILES.getlist('file')
        for file in files:
            AttachmentFile.objects.create(
                activity=form.cleaned_data['activity'],
                file=file
            )
        activity = form.cleaned_data['activity']
        self.success_url = reverse_lazy('crm:lead-activities', kwargs={'pk': activity.lead.pk})
        return super().form_valid(form)


# ------------------------ Product Categories ------------------------
class ProductCategoryView(LoginRequiredMixin, generic.ListView):
    template_name = 'crm/product_categories/categoies_list.html'
    context_object_name = 'objects'
    model = ProductCategory

    def get_paginate_by(self, queryset):
        paginate_by = self.request.GET.get('paginate_by', None)
        if paginate_by and 0 < int(paginate_by) <= 100:
            return paginate_by
        return 10

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["objects_count"] = self.get_queryset().count()
        return context

    def get_queryset(self):
        user_org = getattr(self.request.user, 'org', None)
        qs = self.model.objects.all()
        if user_org:
            qs = qs.filter(org=user_org)
        elif not self.request.user.is_superuser:
            return self.model.objects.none()
        product_filtered_list = ProductCategoryFilter(self.request.GET, queryset=qs)
        return product_filtered_list.qs


class ProductCategoryCreateView(LoginRequiredMixin, SuccessMessageMixin, generic.CreateView):
    template_name = 'crm/product_categories/categoies_list.html'
    model = ProductCategory
    fields = ('title', )
    success_message = 'دسته محصول ایجاد گردید'
    success_url = reverse_lazy('crm:products-categories')

    def form_valid(self, form):
        if getattr(self.request.user, 'org', None):
            form.instance.org = self.request.user.org
        return super().form_valid(form)


class ProductCategoryUpdateView(LoginRequiredMixin, SuccessMessageMixin, generic.UpdateView):
    template_name = 'crm/product_categories/categoies_list.html'
    model = ProductCategory
    fields = ('title', )
    success_message = 'دسته محصول به‌روزرسانی گردید'
    success_url = reverse_lazy('crm:products-categories')

    def get_queryset(self):
        qs = super().get_queryset()
        user_org = getattr(self.request.user, 'org', None)
        if user_org:
            return qs.filter(org=user_org)
        return qs.none() if not self.request.user.is_superuser else qs


class ProductCategoryDeleteView(LoginRequiredMixin, SuccessMessageMixin, generic.DeleteView):
    template_name = 'crm/product_categories/categoies_list.html'
    model = ProductCategory
    success_message = 'دسته محصول حذف گردید'
    success_url = reverse_lazy('crm:products-categories')

    def get_queryset(self):
        qs = super().get_queryset()
        user_org = getattr(self.request.user, 'org', None)
        if user_org:
            return qs.filter(org=user_org)
        return qs.none() if not self.request.user.is_superuser else qs



# ------------------------ Customers ------------------------
class CustomerView(LoginRequiredMixin, generic.ListView):
    template_name = 'crm/customers/customers_list.html'
    context_object_name = 'objects'
    model = Customer

    def get_paginate_by(self, queryset):
        paginate_by = self.request.GET.get('paginate_by', None)
        if paginate_by and 0 < int(paginate_by) <= 100:
            return paginate_by
        return 10

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["objects_count"] = self.get_queryset().count()
        return context

    def get_queryset(self):
        qs = self.model.objects.all()
        product_filtered_list = CustomerFilter(self.request.GET, queryset=qs)
        return product_filtered_list.qs


class CustomerDetailView(LoginRequiredMixin, generic.DeleteView):
    template_name = 'crm/customers/customer_details.html'
    model = Customer


class CustomerCreateView(LoginRequiredMixin, SuccessMessageMixin, generic.CreateView):
    template_name = 'crm/customers/customers_list.html'
    model = ProductCategory
    fields = ('title', )
    success_message = 'مشتری ایجاد گردید'
    success_url = reverse_lazy('crm:products-categories')


class CustomerUpdateView(LoginRequiredMixin, SuccessMessageMixin, generic.UpdateView):
    template_name = 'crm/customers/customer_details.html'
    model = ProductCategory
    fields = ('title', )
    success_message = 'مشتری به‌روزرسانی گردید'
    success_url = reverse_lazy('crm:products-categories')


class CustomerDeleteView(LoginRequiredMixin, SuccessMessageMixin, generic.DeleteView):
    template_name = 'crm/product_categories/categoies_list.html'
    model = ProductCategory
    success_message = 'مشتری حذف گردید'
    success_url = reverse_lazy('crm:customers')


class CustomerImportView(LoginRequiredMixin, SuccessMessageMixin, generic.FormView):
    template_name = 'crm/customers/import_customers.html'
    success_url = reverse_lazy('shop:import-products')
    form_class = ImportCustomersForm

    def form_valid(self, form):
        request = self.request
        try:
            imported_file = form.cleaned_data['imported_file']
        except Exception as e:
            imported_file = False

        if imported_file:
            data_set = imported_file.read().decode('UTF-8')
            data_set_string = io.StringIO(data_set)
            next(data_set_string)
            count = 0
            count_not = 0
            items = []
            bad_items = []
            for column in csv.reader(data_set_string, delimiter=',', quotechar="|"):
                try:
                    if column[0].isdigit():
                        new_item = Customer()
                        new_item.id = column[0]
                        new_item.full_name = column[1]
                        new_item.phone = column[2]
                        new_item.email = column[3]
                        new_item.province = column[4]
                        new_item.city = column[5]
                        new_item.joined_at = int(column[6])
                        items.append(new_item)
                    else:
                        count_not += 1
                        bad_items.append({'id': column[0], 'full_name': column[1]})
                except:
                    count_not += 1
                    bad_items.append({'id': column[0], 'full_name': column[1]})

            if items:
                try:
                    created = Customer.objects.bulk_create(items, ignore_conflicts=False)
                    created_count = len(created)
                    messages.success(request, f"{created_count} مورد ثبت شد. تعداد خطاها: {count_not}")
                except:
                    messages.error(request, f"فرمت ارسالی صحیح نمی‌باشد!")

            else:
                print(bad_items)
                messages.warning(request, "هیچ موردی ثبت نشد!")

        return super().form_valid(form)



# ------------------------ Orders ------------------------
class OrderView(LoginRequiredMixin, generic.ListView):
    template_name = 'crm/orders/orders_list.html'
    context_object_name = 'objects'
    model = Order

    def get_paginate_by(self, queryset):
        paginate_by = self.request.GET.get('paginate_by', None)
        if paginate_by and 0 < int(paginate_by) <= 100:
            return paginate_by
        return 10

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["objects_count"] = self.get_queryset().count()
        return context

    def get_queryset(self):
        qs = self.model.objects.all()
        product_filtered_list = OrderFilter(self.request.GET, queryset=qs)

        return product_filtered_list.qs


class LeadStatusUpdateView(LoginRequiredMixin, CrmAccessMixin, SuccessMessageMixin, generic.UpdateView):
    model = Lead
    form_class = LeadStatusForm
    template_name = 'crm/leads/leads.html'
    success_message = 'وضعیت سرنخ با موفقیت به‌روزرسانی شد'

    def get_success_url(self):
        return self.request.META.get('HTTP_REFERER')