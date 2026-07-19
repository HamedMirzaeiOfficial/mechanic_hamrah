import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../core/router/app_navigator.dart';
import '../../core/layout/mh_app_shell.dart';
import '../../features/auth/models/auth_models.dart';
import '../../features/auth/providers/auth_provider.dart';
import '../../features/auth/screens/login_screen.dart';
import '../../features/auth/screens/register_screen.dart';
import '../../features/auth/screens/verify_otp_screen.dart';
import '../../features/auth/screens/welcome_screen.dart';
import '../../features/blog/screens/blog_screens.dart';
import '../../features/profile/screens/profile_screen.dart';
import '../../features/tools/screens/calculator_screens.dart';
import '../../features/tools/screens/extra_tool_screens.dart';
import '../../features/tools/screens/maintenance_checklist_screen.dart';
import '../../features/tools/screens/mechanic_tools_screens.dart';
import '../../features/tools/screens/tools_screen.dart';
import '../../features/customer/screens/customer_screens.dart';
import '../../features/workshop/screens/workshop_dashboard_screen.dart';
import '../../features/workshop/screens/workshop_panel_screens.dart';
import '../../features/customer/screens/customer_hub_screens.dart';
import '../../features/workshop/screens/workshop_manage_screen.dart';
import '../../features/workshop/screens/workshop_extra_screens.dart';

Widget _toolScreenForSlug(String slug) {
  switch (slug) {
    case 'price-estimate':
      return const PriceEstimateScreen();
    case 'oil-interval':
      return const OilIntervalScreen();
    case 'tire-pressure':
      return const TirePressureScreen();
    case 'fuel-consumption':
      return const FuelConsumptionScreen();
    case 'maintenance-checklist':
      return const MaintenanceChecklistScreen();
    case 'service-reminder':
      return const ServiceReminderScreen();
    case 'find-workshop':
      return const FindWorkshopScreen();
    case 'gps':
      return const GpsScreen();
    case 'unit-converter':
      return const UnitConverterScreen();
    case 'parts-markup':
      return const PartsMarkupScreen();
    case 'labor-cost':
      return const LaborCostScreen();
    case 'oil-viscosity':
      return const OilViscosityScreen();
    case 'obd-codes':
      return const ObdCodesScreen();
    case 'torque-guide':
      return const TorqueGuideScreen();
    case 'battery-guide':
      return const BatteryGuideScreen();
    case 'warning-lights':
      return const WarningLightsScreen();
    default:
      return const Scaffold(body: Center(child: Text('ابزار یافت نشد')));
  }
}

final routerProvider = Provider<GoRouter>((ref) {
  final listenable = _AuthListenable(ref);
  ref.onDispose(listenable.dispose);

  return GoRouter(
    navigatorKey: rootNavigatorKey,
    initialLocation: '/',
    refreshListenable: listenable,
    redirect: (context, state) {
      final auth = ref.read(authProvider);
      final isLoading = auth.isLoading;
      final isAuth = auth.isAuthenticated;
      final hasPendingOtp = auth.pendingOtp != null;
      final path = state.matchedLocation;

      if (isLoading) return null;

      final isAuthRoute = path.startsWith('/login') ||
          path.startsWith('/register') ||
          path == '/verify';

      if (!isAuth && !hasPendingOtp) {
        final protected = path.startsWith('/home') ||
            path.startsWith('/blog') ||
            path.startsWith('/profile') ||
            path.startsWith('/tools') ||
            path.startsWith('/vehicles') ||
            path.startsWith('/garage') ||
            path.startsWith('/discover') ||
            path.startsWith('/manage') ||
            path.startsWith('/service-book') ||
            path.startsWith('/appointments') ||
            path.startsWith('/workshop');
        if (protected) return '/';
      }
      if (!isAuth && hasPendingOtp && path != '/verify') return '/verify';
      if (isAuth && isAuthRoute) {
        if (auth.user?.userType == UserFlow.workshop) return '/home';
        return '/garage';
      }

      if (isAuth && path.startsWith('/blog') && auth.user?.userType == UserFlow.workshop) {
        return null;
      }

      return null;
    },
    routes: [
      GoRoute(path: '/', builder: (_, __) => const WelcomeScreen()),
      GoRoute(
        path: '/login',
        builder: (context, state) => LoginScreen(
          flow: state.extra as UserFlow? ?? UserFlow.customer,
        ),
      ),
      GoRoute(
        path: '/register',
        builder: (context, state) => RegisterScreen(
          flow: state.extra as UserFlow? ?? UserFlow.customer,
        ),
      ),
      GoRoute(path: '/verify', builder: (_, __) => const VerifyOtpScreen()),
      ShellRoute(
        builder: (context, state, child) => MhAppShell(child: child),
        routes: [
          GoRoute(
            path: '/home',
            builder: (context, state) {
              final userType = ref.read(authProvider).user?.userType;
              if (userType == UserFlow.workshop) {
                return const WorkshopDashboardScreen();
              }
              return const ToolsScreen();
            },
          ),
          GoRoute(path: '/tools', builder: (_, __) => const ToolsScreen()),
          GoRoute(path: '/garage', builder: (_, __) => const CustomerGarageScreen()),
          GoRoute(path: '/discover', builder: (_, __) => const CustomerDiscoverScreen()),
          GoRoute(path: '/manage', builder: (_, __) => const WorkshopManageScreen()),
          GoRoute(path: '/vehicles', builder: (_, __) => const MyVehiclesScreen()),
          GoRoute(path: '/blog', builder: (_, __) => const BlogListScreen()),
          GoRoute(path: '/profile', builder: (_, __) => const ProfileScreen()),
        ],
      ),
      GoRoute(path: '/service-book', builder: (_, __) => const ServiceBookScreen()),
      GoRoute(path: '/appointments', builder: (_, __) => const AppointmentsScreen()),
      GoRoute(
        path: '/appointments/book',
        builder: (context, state) {
          final extra = state.extra as Map<String, dynamic>? ?? {};
          return BookAppointmentScreen(
            workshopId: extra['workshop_id'] as int? ?? 0,
            workshopName: extra['workshop_name'] as String? ?? 'کارگاه',
          );
        },
      ),
      GoRoute(path: '/workshop/customers', builder: (_, __) => const WorkshopCustomersScreen()),
      GoRoute(path: '/workshop/invoices', builder: (_, __) => const WorkshopInvoicesScreen()),
      GoRoute(path: '/workshop/invoices/new', builder: (_, __) => const WorkshopInvoiceFormScreen()),
      GoRoute(path: '/workshop/reminders', builder: (_, __) => const WorkshopRemindersScreen()),
      GoRoute(path: '/workshop/appointments', builder: (_, __) => const WorkshopAppointmentsScreen()),
      GoRoute(path: '/workshop/vehicles', builder: (_, __) => const WorkshopVehiclesScreen()),
      GoRoute(path: '/workshop/accounting', builder: (_, __) => const WorkshopAccountingScreen()),
      GoRoute(path: '/workshop/sms', builder: (_, __) => const WorkshopSmsScreen()),
      GoRoute(path: '/workshop/settings', builder: (_, __) => const WorkshopSettingsScreen()),
      GoRoute(
        path: '/blog/:slug',
        builder: (context, state) => BlogDetailScreen(slug: state.pathParameters['slug']!),
      ),
      GoRoute(
        path: '/tools/:slug',
        builder: (context, state) => _toolScreenForSlug(state.pathParameters['slug']!),
      ),
    ],
  );
});

class _AuthListenable extends ChangeNotifier {
  _AuthListenable(this.ref) {
    ref.listen<AuthState>(authProvider, (_, __) => notifyListeners());
  }

  final Ref ref;
}
