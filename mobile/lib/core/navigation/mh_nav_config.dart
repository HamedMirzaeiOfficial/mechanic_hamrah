import 'package:flutter/material.dart';

import '../theme/mh_theme.dart';

class MhNavDestination {
  const MhNavDestination({
    required this.path,
    required this.icon,
    required this.activeIcon,
    required this.label,
    this.emphasis = false,
  });

  final String path;
  final IconData icon;
  final IconData activeIcon;
  final String label;
  final bool emphasis;
}

List<MhNavDestination> customerNavDestinations() => const [
      MhNavDestination(
        path: '/tools',
        icon: Icons.apps_rounded,
        activeIcon: Icons.apps,
        label: 'ابزارها',
      ),
      MhNavDestination(
        path: '/garage',
        icon: Icons.garage_outlined,
        activeIcon: Icons.garage_rounded,
        label: 'خودروی من',
        emphasis: true,
      ),
      MhNavDestination(
        path: '/discover',
        icon: Icons.storefront_outlined,
        activeIcon: Icons.storefront_rounded,
        label: 'کارگاه‌ها',
      ),
      MhNavDestination(
        path: '/profile',
        icon: Icons.person_outline_rounded,
        activeIcon: Icons.person_rounded,
        label: 'حساب',
      ),
    ];

List<MhNavDestination> workshopNavDestinations() => const [
      MhNavDestination(
        path: '/home',
        icon: Icons.space_dashboard_outlined,
        activeIcon: Icons.space_dashboard_rounded,
        label: 'داشبورد',
      ),
      MhNavDestination(
        path: '/manage',
        icon: Icons.grid_view_rounded,
        activeIcon: Icons.grid_view,
        label: 'مدیریت',
        emphasis: true,
      ),
      MhNavDestination(
        path: '/tools',
        icon: Icons.handyman_outlined,
        activeIcon: Icons.handyman_rounded,
        label: 'ابزار فنی',
      ),
      MhNavDestination(
        path: '/profile',
        icon: Icons.person_outline_rounded,
        activeIcon: Icons.person_rounded,
        label: 'حساب',
      ),
    ];

class MhMenuItem {
  const MhMenuItem({
    required this.title,
    required this.subtitle,
    required this.icon,
    required this.route,
    required this.color,
    this.badge,
  });

  final String title;
  final String subtitle;
  final IconData icon;
  final String route;
  final Color color;
  final String? badge;
}

class MhMenuSection {
  const MhMenuSection({
    required this.title,
    required this.icon,
    required this.items,
  });

  final String title;
  final IconData icon;
  final List<MhMenuItem> items;
}

List<MhMenuSection> customerGarageSections() => const [
      MhMenuSection(
        title: 'خدمات خودرو',
        icon: Icons.directions_car_filled_outlined,
        items: [
          MhMenuItem(
            title: 'خودروهای من',
            subtitle: 'ثبت پلاک، برند و کیلومتر',
            icon: Icons.directions_car_outlined,
            route: '/vehicles',
            color: MhColors.primary,
          ),
          MhMenuItem(
            title: 'دفترچه سرویس',
            subtitle: 'سوابق تعمیرات و فاکتور کارگاه',
            icon: Icons.menu_book_outlined,
            route: '/service-book',
            color: MhColors.teal,
          ),
          MhMenuItem(
            title: 'نوبت‌های من',
            subtitle: 'رزرو و پیگیری نوبت تعمیرگاه',
            icon: Icons.event_available_outlined,
            route: '/appointments',
            color: MhColors.accent,
          ),
        ],
      ),
      MhMenuSection(
        title: 'ابزارهای مرتبط',
        icon: Icons.build_outlined,
        items: [
          MhMenuItem(
            title: 'یادآور سرویس',
            subtitle: 'یادآوری شخصی تعویض روغن و سرویس',
            icon: Icons.notifications_active_outlined,
            route: '/tools/service-reminder',
            color: MhColors.purple,
          ),
          MhMenuItem(
            title: 'چک‌لیست سرویس',
            subtitle: 'اقلام دوره‌ای قابل تیک‌زدن',
            icon: Icons.checklist_rtl,
            route: '/tools/maintenance-checklist',
            color: MhColors.success,
          ),
        ],
      ),
    ];

List<MhMenuSection> customerDiscoverSections() => const [
      MhMenuSection(
        title: 'کارگاه و ردیابی',
        icon: Icons.location_on_outlined,
        items: [
          MhMenuItem(
            title: 'جستجوی کارگاه',
            subtitle: 'امتیاز، آدرس و رزرو آنلاین',
            icon: Icons.search_rounded,
            route: '/tools/find-workshop',
            color: Color(0xFF64748B),
          ),
          MhMenuItem(
            title: 'ردیاب GPS',
            subtitle: 'خرید ردیاب و موقعیت خودرو',
            icon: Icons.gps_fixed_rounded,
            route: '/tools/gps',
            color: Color(0xFF6366F1),
          ),
        ],
      ),
      MhMenuSection(
        title: 'آموزش و مطالب',
        icon: Icons.menu_book_outlined,
        items: [
          MhMenuItem(
            title: 'مقالات فنی',
            subtitle: 'راهنماها و نکات نگهداری خودرو',
            icon: Icons.article_outlined,
            route: '/blog',
            color: MhColors.primary,
          ),
        ],
      ),
    ];

List<MhMenuSection> workshopManageSections({int pendingAppointments = 0}) => [
      MhMenuSection(
        title: 'عملیات روزانه',
        icon: Icons.bolt_outlined,
        items: [
          MhMenuItem(
            title: 'نوبت‌ها',
            subtitle: 'تأیید و رد درخواست مشتریان',
            icon: Icons.event_available_outlined,
            route: '/workshop/appointments',
            color: MhColors.accent,
            badge: pendingAppointments > 0 ? '$pendingAppointments' : null,
          ),
          MhMenuItem(
            title: 'فاکتور جدید',
            subtitle: 'صدور فاکتور سریع برای مشتری',
            icon: Icons.add_card_outlined,
            route: '/workshop/invoices/new',
            color: MhColors.success,
          ),
          MhMenuItem(
            title: 'مشتری جدید',
            subtitle: 'ثبت مشتری و شماره تماس',
            icon: Icons.person_add_alt_1_outlined,
            route: '/workshop/customers',
            color: MhColors.primary,
          ),
        ],
      ),
      const MhMenuSection(
        title: 'مدیریت کارگاه',
        icon: Icons.folder_open_outlined,
        items: [
          MhMenuItem(
            title: 'مشتریان',
            subtitle: 'لیست و اطلاعات تماس',
            icon: Icons.people_outline,
            route: '/workshop/customers',
            color: MhColors.primary,
          ),
          MhMenuItem(
            title: 'فاکتورها',
            subtitle: 'لیست و وضعیت پرداخت',
            icon: Icons.receipt_long_outlined,
            route: '/workshop/invoices',
            color: MhColors.teal,
          ),
          MhMenuItem(
            title: 'خودروها',
            subtitle: 'خودروهای ثبت‌شده مشتریان',
            icon: Icons.directions_car_outlined,
            route: '/workshop/vehicles',
            color: Color(0xFF0EA5E9),
          ),
          MhMenuItem(
            title: 'یادآورها',
            subtitle: 'سررسید سرویس و کیلومتر',
            icon: Icons.notifications_outlined,
            route: '/workshop/reminders',
            color: MhColors.purple,
          ),
        ],
      ),
      const MhMenuSection(
        title: 'مالی و ارتباطات',
        icon: Icons.account_balance_wallet_outlined,
        items: [
          MhMenuItem(
            title: 'حسابداری',
            subtitle: 'درآمد، هزینه و سود',
            icon: Icons.pie_chart_outline,
            route: '/workshop/accounting',
            color: MhColors.purple,
          ),
          MhMenuItem(
            title: 'پیامک مشتریان',
            subtitle: 'اطلاع‌رسانی و کمپین',
            icon: Icons.sms_outlined,
            route: '/workshop/sms',
            color: MhColors.teal,
          ),
          MhMenuItem(
            title: 'تنظیمات کارگاه',
            subtitle: 'اطلاعات، دسته‌بندی و لیست ویژه',
            icon: Icons.settings_outlined,
            route: '/workshop/settings',
            color: Color(0xFF64748B),
          ),
        ],
      ),
      const MhMenuSection(
        title: 'ابزار فنی سریع',
        icon: Icons.handyman_outlined,
        items: [
          MhMenuItem(
            title: 'قیمت قطعه',
            subtitle: 'محاسبه حاشیه سود',
            icon: Icons.sell_outlined,
            route: '/tools/parts-markup',
            color: MhColors.accent,
          ),
          MhMenuItem(
            title: 'اجرت فاکتور',
            subtitle: 'برآورد دستمزد و مالیات',
            icon: Icons.payments_outlined,
            route: '/tools/labor-cost',
            color: MhColors.success,
          ),
          MhMenuItem(
            title: 'کد خطای OBD',
            subtitle: 'مرجع کدهای دیاگ',
            icon: Icons.memory_outlined,
            route: '/tools/obd-codes',
            color: Color(0xFF6366F1),
          ),
        ],
      ),
    ];
