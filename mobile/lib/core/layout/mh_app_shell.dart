import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../navigation/mh_nav_config.dart';
import '../theme/mh_decorations.dart';
import '../theme/mh_theme.dart';
import '../../features/auth/models/auth_models.dart';
import '../../features/auth/providers/auth_provider.dart';

const double kMhBottomNavHeight = 72;

class MhAppShell extends ConsumerStatefulWidget {
  const MhAppShell({super.key, required this.child});

  final Widget child;

  @override
  ConsumerState<MhAppShell> createState() => _MhAppShellState();
}

class _MhAppShellState extends ConsumerState<MhAppShell> {
  int? _workshopPendingBadge;

  @override
  void initState() {
    super.initState();
    _loadWorkshopBadge();
  }

  Future<void> _loadWorkshopBadge() async {
    final user = ref.read(authProvider).user;
    if (user?.userType != UserFlow.workshop) return;
    try {
      final data = await ref.read(apiClientProvider).get('/workshop/dashboard/');
      final stats = data['stats'] as Map<String, dynamic>? ?? {};
      if (mounted) {
        setState(() {
          _workshopPendingBadge = (stats['appointments_pending'] as num?)?.toInt() ?? 0;
        });
      }
    } catch (_) {}
  }

  int _selectedIndex(List<MhNavDestination> destinations, String location) {
    for (var i = 0; i < destinations.length; i++) {
      if (location == destinations[i].path || location.startsWith('${destinations[i].path}/')) {
        return i;
      }
    }
    if (location.startsWith('/workshop')) {
      final manageIndex = destinations.indexWhere((d) => d.path == '/manage');
      if (manageIndex >= 0) return manageIndex;
    }
    if (location.startsWith('/vehicles') ||
        location.startsWith('/service-book') ||
        location.startsWith('/appointments')) {
      final garageIndex = destinations.indexWhere((d) => d.path == '/garage');
      if (garageIndex >= 0) return garageIndex;
    }
    if (location.startsWith('/tools/find-workshop') || location.startsWith('/tools/gps')) {
      final discoverIndex = destinations.indexWhere((d) => d.path == '/discover');
      if (discoverIndex >= 0) return discoverIndex;
    }
    return 0;
  }

  String? _badgeFor(MhNavDestination item) {
    if (item.path == '/manage' && (_workshopPendingBadge ?? 0) > 0) {
      return _workshopPendingBadge! > 9 ? '9+' : '$_workshopPendingBadge';
    }
    return null;
  }

  @override
  Widget build(BuildContext context) {
    final user = ref.watch(authProvider).user;
    final isWorkshop = user?.userType == UserFlow.workshop;
    final location = GoRouterState.of(context).matchedLocation;
    final destinations = isWorkshop ? workshopNavDestinations() : customerNavDestinations();
    final selectedIndex = _selectedIndex(destinations, location);

    return Scaffold(
      backgroundColor: MhColors.background,
      body: widget.child,
      bottomNavigationBar: _MhBottomNavBar(
        destinations: destinations,
        selectedIndex: selectedIndex,
        badgeFor: _badgeFor,
        onSelected: (index) {
          final path = destinations[index].path;
          if (path != location) context.go(path);
        },
      ),
    );
  }
}

class _MhBottomNavBar extends StatelessWidget {
  const _MhBottomNavBar({
    required this.destinations,
    required this.selectedIndex,
    required this.onSelected,
    required this.badgeFor,
  });

  final List<MhNavDestination> destinations;
  final int selectedIndex;
  final ValueChanged<int> onSelected;
  final String? Function(MhNavDestination item) badgeFor;

  @override
  Widget build(BuildContext context) {
    return Container(
      decoration: BoxDecoration(
        color: MhColors.surface,
        borderRadius: const BorderRadius.vertical(top: Radius.circular(26)),
        border: Border(top: BorderSide(color: MhColors.border.withValues(alpha: 0.55))),
        boxShadow: [
          BoxShadow(
            color: MhColors.dark.withValues(alpha: 0.09),
            blurRadius: 28,
            offset: const Offset(0, -10),
          ),
        ],
      ),
      child: SafeArea(
        top: false,
        minimum: const EdgeInsets.only(bottom: 8),
        child: Padding(
          padding: const EdgeInsets.fromLTRB(10, 8, 10, 4),
          child: Row(
            children: List.generate(destinations.length, (index) {
              final item = destinations[index];
              return Expanded(
                child: _NavTile(
                  item: item,
                  selected: index == selectedIndex,
                  badge: badgeFor(item),
                  onTap: () => onSelected(index),
                ),
              );
            }),
          ),
        ),
      ),
    );
  }
}

class _NavTile extends StatelessWidget {
  const _NavTile({
    required this.item,
    required this.selected,
    required this.onTap,
    this.badge,
  });

  final MhNavDestination item;
  final bool selected;
  final VoidCallback onTap;
  final String? badge;

  @override
  Widget build(BuildContext context) {
    final emphasis = item.emphasis;
    final active = selected;

    return Material(
      color: Colors.transparent,
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(18),
        splashColor: MhColors.primary.withValues(alpha: 0.08),
        child: AnimatedContainer(
          duration: const Duration(milliseconds: 240),
          curve: Curves.easeOutCubic,
          padding: EdgeInsets.symmetric(vertical: emphasis ? 2 : 4, horizontal: 4),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Stack(
                clipBehavior: Clip.none,
                children: [
                  AnimatedContainer(
                    duration: const Duration(milliseconds: 240),
                    width: emphasis ? 46 : 38,
                    height: emphasis ? 46 : 38,
                    decoration: BoxDecoration(
                      gradient: active ? MhDecorations.heroGradient : null,
                      color: active
                          ? null
                          : emphasis
                              ? MhColors.primary.withValues(alpha: 0.08)
                              : MhColors.background,
                      borderRadius: BorderRadius.circular(emphasis ? 15 : 12),
                      border: !active && emphasis
                          ? Border.all(color: MhColors.primary.withValues(alpha: 0.18))
                          : null,
                      boxShadow: active
                          ? [
                              BoxShadow(
                                color: MhColors.primary.withValues(alpha: emphasis ? 0.28 : 0.18),
                                blurRadius: emphasis ? 12 : 8,
                                offset: Offset(0, emphasis ? 4 : 3),
                              ),
                            ]
                          : null,
                    ),
                    child: Icon(
                      active ? item.activeIcon : item.icon,
                      size: emphasis ? 22 : 19,
                      color: active ? Colors.white : (emphasis ? MhColors.primary : MhColors.textLight),
                    ),
                  ),
                  if (badge != null)
                    Positioned(
                      top: -4,
                      left: -4,
                      child: Container(
                        padding: const EdgeInsets.symmetric(horizontal: 5, vertical: 2),
                        decoration: BoxDecoration(
                          color: MhColors.danger,
                          borderRadius: BorderRadius.circular(999),
                          border: Border.all(color: MhColors.surface, width: 1.5),
                        ),
                        child: Text(
                          badge!,
                          style: const TextStyle(
                            fontFamily: MhFonts.family,
                            fontSize: 9,
                            fontWeight: FontWeight.w800,
                            color: Colors.white,
                            height: 1,
                          ),
                        ),
                      ),
                    ),
                ],
              ),
              SizedBox(height: emphasis ? 5 : 4),
              Text(
                item.label,
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: TextStyle(
                  fontFamily: MhFonts.family,
                  fontSize: emphasis ? 11 : 10,
                  fontWeight: active ? FontWeight.w800 : FontWeight.w600,
                  color: active ? MhColors.primary : MhColors.textLight,
                  height: 1.0,
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
