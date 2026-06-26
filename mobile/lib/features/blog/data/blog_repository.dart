import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_client.dart';
import '../../auth/providers/auth_provider.dart';

class ArticleSummary {
  const ArticleSummary({
    required this.slug,
    required this.title,
    required this.metaDescription,
    required this.reedTime,
    required this.views,
    required this.thumbnailUrl,
    required this.createdAtJalali,
    this.categoryTitle,
  });

  factory ArticleSummary.fromJson(Map<String, dynamic> json) {
    final category = json['category'] as Map<String, dynamic>?;
    return ArticleSummary(
      slug: json['slug'] as String,
      title: json['title'] as String? ?? '',
      metaDescription: json['meta_description'] as String? ?? '',
      reedTime: json['reed_time'] as int? ?? 0,
      views: json['views'] as int? ?? 0,
      thumbnailUrl: json['thumbnail_url'] as String?,
      createdAtJalali: json['created_at_jalali'] as String? ?? '',
      categoryTitle: category?['title'] as String?,
    );
  }

  final String slug;
  final String title;
  final String metaDescription;
  final int reedTime;
  final int views;
  final String? thumbnailUrl;
  final String createdAtJalali;
  final String? categoryTitle;
}

class ArticleDetail extends ArticleSummary {
  const ArticleDetail({
    required super.slug,
    required super.title,
    required super.metaDescription,
    required super.reedTime,
    required super.views,
    required super.thumbnailUrl,
    required super.createdAtJalali,
    super.categoryTitle,
    required this.body,
  });

  factory ArticleDetail.fromJson(Map<String, dynamic> json) {
    final base = ArticleSummary.fromJson(json);
    return ArticleDetail(
      slug: base.slug,
      title: base.title,
      metaDescription: base.metaDescription,
      reedTime: base.reedTime,
      views: base.views,
      thumbnailUrl: base.thumbnailUrl,
      createdAtJalali: base.createdAtJalali,
      categoryTitle: base.categoryTitle,
      body: json['body'] as String? ?? '',
    );
  }

  final String body;
}

class BlogRepository {
  BlogRepository(this._client);

  final ApiClient _client;

  Future<List<ArticleSummary>> fetchArticles({String? audience}) async {
    final query = audience != null && audience.isNotEmpty
        ? '?audience=${Uri.encodeQueryComponent(audience)}'
        : '';
    final data = await _client.get('/blog/articles/$query');
    final list = data['results'] as List<dynamic>? ?? [];
    return list.map((e) => ArticleSummary.fromJson(e as Map<String, dynamic>)).toList();
  }

  Future<ArticleDetail> fetchArticle(String slug) async {
    final data = await _client.get('/blog/articles/$slug/');
    return ArticleDetail.fromJson(data);
  }
}

final blogRepositoryProvider = Provider<BlogRepository>((ref) {
  return BlogRepository(ref.watch(apiClientProvider));
});
