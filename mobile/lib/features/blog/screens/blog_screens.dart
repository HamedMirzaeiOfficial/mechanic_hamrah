import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../core/layout/mh_page_scaffold.dart';
import '../../../core/theme/mh_decorations.dart';
import '../../../core/theme/mh_theme.dart';
import '../../../core/widgets/mh_widgets.dart';
import '../../auth/models/auth_models.dart';
import '../../auth/providers/auth_provider.dart';
import '../data/blog_repository.dart';

class BlogListScreen extends ConsumerStatefulWidget {
  const BlogListScreen({super.key});

  @override
  ConsumerState<BlogListScreen> createState() => _BlogListScreenState();
}

class _BlogListScreenState extends ConsumerState<BlogListScreen> {
  List<ArticleSummary> _articles = [];
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    try {
      final user = ref.read(authProvider).user;
      final audience = user?.userType == UserFlow.workshop ? 'workshop' : 'customer';
      final articles = await ref.read(blogRepositoryProvider).fetchArticles(audience: audience);
      setState(() {
        _articles = articles;
        _loading = false;
      });
    } catch (_) {
      setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final isWorkshop = ref.watch(authProvider).user?.userType == UserFlow.workshop;
    return MhPageScaffold(
      title: isWorkshop ? 'مقالات کارگاه' : 'مقالات مشتری',
      subtitle: isWorkshop ? 'راهنماهای فنی و مدیریت تعمیرگاه' : 'راهنمای نگهداری خودرو',
      onRefresh: _load,
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : _articles.isEmpty
              ? const MhEmptyState(message: 'مقاله‌ای یافت نشد', icon: Icons.article_outlined)
              : ListView.separated(
                  padding: const EdgeInsets.fromLTRB(20, 12, 20, 24),
                  itemCount: _articles.length + 1,
                  separatorBuilder: (_, index) => SizedBox(height: index == 0 ? 20 : 12),
                  itemBuilder: (context, index) {
                    if (index == 0) {
                      return MhInternalHero(
                        title: isWorkshop ? 'مقالات تخصصی کارگاه' : 'مقالات تخصصی خودرو',
                        subtitle: isWorkshop
                            ? 'مدیریت کسب‌وکار، فاکتور و نکات فنی'
                            : 'راهنمای نگهداری، سرویس و نکات کاربردی',
                        icon: Icons.menu_book_rounded,
                        accentColor: MhColors.purple,
                      );
                    }
                    final article = _articles[index - 1];
                    return _ArticleCard(
                      article: article,
                      onTap: () => context.push('/blog/${article.slug}'),
                    );
                  },
                ),
    );
  }
}

class _ArticleCard extends StatelessWidget {
  const _ArticleCard({required this.article, required this.onTap});

  final ArticleSummary article;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return Material(
      color: Colors.transparent,
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(MhRadii.lg),
        child: Ink(
          decoration: MhDecorations.card(elevated: true),
          padding: const EdgeInsets.all(14),
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              ClipRRect(
                borderRadius: BorderRadius.circular(14),
                child: article.thumbnailUrl != null
                    ? Image.network(
                        article.thumbnailUrl!,
                        width: 80,
                        height: 80,
                        fit: BoxFit.cover,
                        errorBuilder: (_, __, ___) => _thumbPlaceholder(),
                      )
                    : _thumbPlaceholder(),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    if (article.categoryTitle != null)
                      Container(
                        padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                        decoration: BoxDecoration(
                          color: MhColors.primary.withValues(alpha: 0.1),
                          borderRadius: BorderRadius.circular(999),
                        ),
                        child: Text(
                          article.categoryTitle!,
                          style: MhText.caption.copyWith(color: MhColors.primary, fontWeight: FontWeight.w800, fontSize: 11),
                        ),
                      ),
                    const SizedBox(height: 6),
                    Text(article.title, style: MhText.h2.copyWith(fontSize: 15), maxLines: 2, overflow: TextOverflow.ellipsis),
                    const SizedBox(height: 6),
                    Text(
                      article.metaDescription,
                      maxLines: 2,
                      overflow: TextOverflow.ellipsis,
                      style: MhText.caption.copyWith(height: 1.55),
                    ),
                    const SizedBox(height: 8),
                    Row(
                      children: [
                        const Icon(Icons.schedule, size: 14, color: MhColors.textLight),
                        const SizedBox(width: 4),
                        Text(
                          '${article.createdAtJalali} · ${article.reedTime} دقیقه',
                          style: MhText.caption.copyWith(fontSize: 11),
                        ),
                      ],
                    ),
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _thumbPlaceholder() {
    return Container(
      width: 80,
      height: 80,
      decoration: BoxDecoration(
        gradient: LinearGradient(
          colors: [MhColors.primary.withValues(alpha: 0.14), MhColors.primary.withValues(alpha: 0.05)],
        ),
      ),
      child: const Icon(Icons.article_outlined, color: MhColors.primary),
    );
  }
}

class BlogDetailScreen extends ConsumerStatefulWidget {
  const BlogDetailScreen({super.key, required this.slug});

  final String slug;

  @override
  ConsumerState<BlogDetailScreen> createState() => _BlogDetailScreenState();
}

class _BlogDetailScreenState extends ConsumerState<BlogDetailScreen> {
  ArticleDetail? _article;
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    try {
      final article = await ref.read(blogRepositoryProvider).fetchArticle(widget.slug);
      setState(() {
        _article = article;
        _loading = false;
      });
    } catch (_) {
      setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: MhColors.background,
      appBar: AppBar(title: const Text('مقاله')),
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : _article == null
              ? const MhEmptyState(message: 'مقاله یافت نشد')
              : ListView(
                  padding: const EdgeInsets.fromLTRB(20, 12, 20, 28),
                  children: [
                    if (_article!.thumbnailUrl != null)
                      ClipRRect(
                        borderRadius: BorderRadius.circular(MhRadii.xl),
                        child: Image.network(_article!.thumbnailUrl!, fit: BoxFit.cover),
                      ),
                    const SizedBox(height: 18),
                    Container(
                      padding: const EdgeInsets.all(20),
                      decoration: MhDecorations.card(elevated: true),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(_article!.title, style: MhText.display.copyWith(fontSize: 24)),
                          const SizedBox(height: 8),
                          Text(
                            '${_article!.createdAtJalali} · ${_article!.reedTime} دقیقه مطالعه',
                            style: MhText.caption,
                          ),
                          const SizedBox(height: 18),
                          Text(
                            _stripHtml(_article!.body),
                            style: MhText.body.copyWith(fontSize: 15),
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
    );
  }

  String _stripHtml(String html) {
    return html
        .replaceAll(RegExp(r'<[^>]*>'), '\n')
        .replaceAll(RegExp(r'\n+'), '\n')
        .trim();
  }
}
