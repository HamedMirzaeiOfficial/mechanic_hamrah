import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../core/layout/mh_page_scaffold.dart';
import '../../../core/theme/mh_theme.dart';
import '../../../core/widgets/mh_widgets.dart';
import '../../auth/models/auth_models.dart';
import '../../auth/providers/auth_provider.dart';
import '../data/tools_repository.dart';
import '../providers/tools_providers.dart';

class ToolsScreen extends ConsumerStatefulWidget {
  const ToolsScreen({super.key});

  @override
  ConsumerState<ToolsScreen> createState() => _ToolsScreenState();
}

class _ToolsScreenState extends ConsumerState<ToolsScreen> {
  List<ToolItem> _tools = [];
  List<ToolCategory> _categories = [];
  bool _loading = true;
  String? _error;
  String _search = '';

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final data = await ref.read(toolsRepositoryProvider).fetchIndex();
      if (!mounted) return;
      setState(() {
        _tools = data.tools;
        _categories = data.categories;
        _loading = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _error = mapApiError(e);
        _loading = false;
      });
    }
  }

  List<ToolItem> get _filtered {
    if (_search.trim().isEmpty) return _tools;
    final q = _search.trim();
    return _tools.where((t) => t.title.contains(q) || t.description.contains(q)).toList();
  }

  @override
  Widget build(BuildContext context) {
    final user = ref.watch(authProvider).user;
    final firstName = user?.firstName.isNotEmpty == true ? user!.firstName : 'دوست';
    final isWorkshop = user?.userType == UserFlow.workshop;

    return MhPageScaffold(
      title: isWorkshop ? 'ابزار فنی' : 'ابزارها',
      subtitle: isWorkshop ? 'ماشین‌حساب‌ها و مرجع مکانیک' : 'ماشین‌حساب و راهنمای خودرو',
      onRefresh: _load,
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : ListView(
              physics: const AlwaysScrollableScrollPhysics(),
              padding: const EdgeInsets.fromLTRB(20, 8, 20, 28),
              children: [
                MhInternalHero(
                  title: 'سلام $firstName',
                  subtitle: isWorkshop
                      ? 'ابزارهای محاسباتی و مرجع فنی برای کار روزانه کارگاه.'
                      : 'ابزارهای رایگان برای نگهداری بهتر و آگاهی بیشتر از خودرو.',
                  chips: isWorkshop
                      ? const ['قیمت قطعه', 'اجرت', 'کد OBD']
                      : const ['تخمین قیمت', 'چک‌لیست', 'فشار تایر'],
                  showBrandLogo: true,
                ),
                if (!isWorkshop) ...[
                  const SizedBox(height: 16),
                  SingleChildScrollView(
                    scrollDirection: Axis.horizontal,
                    child: Row(
                      children: [
                        _QuickNavChip(
                          label: 'خودروی من',
                          icon: Icons.garage_rounded,
                          onTap: () => context.go('/garage'),
                        ),
                        const SizedBox(width: 8),
                        _QuickNavChip(
                          label: 'کارگاه‌ها',
                          icon: Icons.storefront_rounded,
                          onTap: () => context.go('/discover'),
                        ),
                      ],
                    ),
                  ),
                ],
                const SizedBox(height: 20),
                if (_error != null) ...[
                  MhErrorBanner(message: _error!),
                  const SizedBox(height: 12),
                  MhPrimaryButton(label: 'تلاش مجدد', icon: Icons.refresh, onPressed: _load),
                  const SizedBox(height: 16),
                ],
                MhSearchField(hint: 'جستجو در ابزارها...', onChanged: (v) => setState(() => _search = v)),
                const SizedBox(height: 22),
                if (_tools.isEmpty && _error == null)
                  MhEmptyState(message: 'ابزاری برای نمایش وجود ندارد', icon: Icons.build_outlined)
                else
                  ..._categories.map((cat) {
                    final items = _filtered.where((t) => t.category == cat.id).toList();
                    if (items.isEmpty) return const SizedBox.shrink();
                    return Padding(
                      padding: const EdgeInsets.only(bottom: 22),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          MhSectionTitle(
                            title: cat.title,
                            icon: categoryIconFor(cat.icon),
                            count: items.length,
                          ),
                          const SizedBox(height: 14),
                          GridView.builder(
                            shrinkWrap: true,
                            physics: const NeverScrollableScrollPhysics(),
                            gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
                              crossAxisCount: 2,
                              mainAxisSpacing: 12,
                              crossAxisSpacing: 12,
                              childAspectRatio: 0.82,
                            ),
                            itemCount: items.length,
                            itemBuilder: (context, index) {
                              final tool = items[index];
                              return MhToolCard(
                                title: tool.title,
                                description: tool.description,
                                color: toolColorFor(tool.color),
                                icon: toolIconFor(tool.icon),
                                status: tool.status,
                                onTap: () => context.push('/tools/${tool.slug}'),
                              );
                            },
                          ),
                        ],
                      ),
                    );
                  }),
              ],
            ),
    );
  }
}

IconData categoryIconFor(String icon) => toolIconFor(icon);

class _QuickNavChip extends StatelessWidget {
  const _QuickNavChip({
    required this.label,
    required this.icon,
    required this.onTap,
  });

  final String label;
  final IconData icon;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return ActionChip(
      onPressed: onTap,
      avatar: Icon(icon, size: 18, color: MhColors.primary),
      label: Text(label, style: MhText.caption.copyWith(fontWeight: FontWeight.w700)),
      backgroundColor: MhColors.primary.withValues(alpha: 0.08),
      side: BorderSide(color: MhColors.primary.withValues(alpha: 0.16)),
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(999)),
    );
  }
}
