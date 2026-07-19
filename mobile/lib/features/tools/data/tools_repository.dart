import '../../../core/network/api_client.dart';
import '../../../core/network/api_exception.dart';

const defaultMaintenanceChecklistItems = [
  ChecklistItem(id: 'oil', label: 'روغن موتور و فیلتر روغن', interval: 'هر ۵۰۰۰–۱۰۰۰۰ کیلومتر'),
  ChecklistItem(id: 'air', label: 'فیلتر هوا', interval: 'هر ۱۵۰۰۰–۲۰۰۰۰ کیلومتر'),
  ChecklistItem(id: 'cabin', label: 'فیلتر کابین', interval: 'هر ۱۰۰۰۰–۱۵۰۰۰ کیلومتر'),
  ChecklistItem(id: 'brake', label: 'لنت و دیسک ترمز', interval: 'هر ۳۰۰۰۰–۵۰۰۰۰ کیلومتر'),
  ChecklistItem(id: 'spark', label: 'شمع و وایر', interval: 'هر ۳۰۰۰۰–۴۰۰۰۰ کیلومتر'),
  ChecklistItem(id: 'coolant', label: 'ضدیخ و مایع رادیاتور', interval: 'هر ۲ سال'),
  ChecklistItem(id: 'battery', label: 'باتری', interval: 'هر ۲–۳ سال'),
  ChecklistItem(id: 'tire', label: 'چرخش و بالانس تایر', interval: 'هر ۱۰۰۰۰ کیلومتر'),
  ChecklistItem(id: 'belt', label: 'تسمه تایم / دینام', interval: 'طبق دفترچه سازنده'),
  ChecklistItem(id: 'ac', label: 'سرویس کولر', interval: 'سالانه'),
];

class ToolItem {
  const ToolItem({
    required this.slug,
    required this.title,
    required this.description,
    required this.category,
    required this.icon,
    required this.color,
    required this.status,
  });

  factory ToolItem.fromJson(Map<String, dynamic> json) {
    return ToolItem(
      slug: json['slug'] as String,
      title: json['title'] as String? ?? '',
      description: json['description'] as String? ?? '',
      category: json['category'] as String? ?? 'calc',
      icon: json['icon'] as String? ?? 'calculator',
      color: json['color'] as String? ?? 'blue',
      status: json['status'] as String? ?? 'live',
    );
  }

  final String slug;
  final String title;
  final String description;
  final String category;
  final String icon;
  final String color;
  final String status;
}

class ToolCategory {
  const ToolCategory({required this.id, required this.title, required this.icon});

  factory ToolCategory.fromJson(Map<String, dynamic> json) {
    return ToolCategory(
      id: json['id'] as String,
      title: json['title'] as String? ?? '',
      icon: json['icon'] as String? ?? 'wrench',
    );
  }

  final String id;
  final String title;
  final String icon;
}

class ChecklistItem {
  const ChecklistItem({required this.id, required this.label, required this.interval});

  factory ChecklistItem.fromJson(Map<String, dynamic> json) {
    return ChecklistItem(
      id: json['id'] as String,
      label: json['label'] as String? ?? '',
      interval: json['interval'] as String? ?? '',
    );
  }

  final String id;
  final String label;
  final String interval;
}

class WorkshopResult {
  const WorkshopResult({
    required this.id,
    required this.name,
    required this.phone,
    required this.address,
    required this.workingHours,
    required this.serviceLabel,
    this.averageRating = 0,
    this.reviewCount = 0,
    this.isFeatured = false,
    this.myRating,
    this.myComment = '',
  });

  factory WorkshopResult.fromJson(Map<String, dynamic> json) {
    final myReview = json['my_review'] as Map<String, dynamic>?;
    return WorkshopResult(
      id: json['id'] as int,
      name: json['name'] as String? ?? '',
      phone: json['phone'] as String? ?? '',
      address: json['address'] as String? ?? '',
      workingHours: json['working_hours'] as String? ?? '',
      serviceLabel: json['service_label'] as String? ?? '',
      averageRating: (json['average_rating'] as num?)?.toDouble() ?? 0,
      reviewCount: json['review_count'] as int? ?? 0,
      isFeatured: json['is_featured'] as bool? ?? false,
      myRating: myReview?['rating'] as int?,
      myComment: myReview?['comment'] as String? ?? '',
    );
  }

  final int id;
  final String name;
  final String phone;
  final String address;
  final String workingHours;
  final String serviceLabel;
  final double averageRating;
  final int reviewCount;
  final bool isFeatured;
  final int? myRating;
  final String myComment;

  String get ratingLabel {
    if (reviewCount == 0) return 'بدون امتیاز';
    return '${averageRating.toStringAsFixed(1)} ($reviewCount نظر)';
  }
}

class ToolsRepository {
  ToolsRepository(this._client);

  final ApiClient _client;

  Future<({List<ToolItem> tools, List<ToolCategory> categories})> fetchIndex() async {
    final data = await _client.get('/tools/');
    final tools = (data['tools'] as List<dynamic>? ?? [])
        .map((e) => ToolItem.fromJson(e as Map<String, dynamic>))
        .toList();
    final categories = (data['categories'] as List<dynamic>? ?? [])
        .map((e) => ToolCategory.fromJson(e as Map<String, dynamic>))
        .toList();
    return (tools: tools, categories: categories);
  }

  Future<Map<String, dynamic>> priceEstimate({
    required String vehicleType,
    required String serviceType,
  }) async {
    return _client.post('/tools/price-estimate/', data: {
      'vehicle_type': vehicleType,
      'service_type': serviceType,
    });
  }

  Future<List<Map<String, dynamic>>> fetchOnlineServicePrices({String? vehicleType}) async {
    final path = vehicleType == null
        ? '/tools/service-prices/'
        : '/tools/service-prices/?vehicle_type=$vehicleType';
    final data = await _client.get(path);
    return (data['prices'] as List<dynamic>? ?? [])
        .map((e) => Map<String, dynamic>.from(e as Map))
        .toList();
  }

  Future<Map<String, dynamic>> oilInterval({
    required int currentKm,
    required int lastOilKm,
    required int intervalKm,
  }) async {
    return _client.post('/tools/oil-interval/', data: {
      'current_km': currentKm,
      'last_oil_km': lastOilKm,
      'interval_km': intervalKm,
    });
  }

  Future<Map<String, dynamic>> tirePressure({
    required String vehicleType,
    required bool loadHeavy,
  }) async {
    return _client.post('/tools/tire-pressure/', data: {
      'vehicle_type': vehicleType,
      'load_heavy': loadHeavy,
    });
  }

  Future<Map<String, dynamic>> fuelConsumption({
    required double distanceKm,
    required double fuelLiters,
    required double fuelPrice,
  }) async {
    return _client.post('/tools/fuel-consumption/', data: {
      'distance_km': distanceKm,
      'fuel_liters': fuelLiters,
      'fuel_price_per_liter': fuelPrice,
    });
  }

  Future<List<ChecklistItem>> fetchChecklist() async {
    try {
      final data = await _client.get('/tools/maintenance-checklist/');
      final items = (data['items'] as List<dynamic>? ?? [])
          .map((e) => ChecklistItem.fromJson(e as Map<String, dynamic>))
          .toList();
      if (items.isNotEmpty) return items;
    } catch (_) {}
    return defaultMaintenanceChecklistItems;
  }

  Future<List<WorkshopResult>> findWorkshops({
    String query = '',
    String service = '',
    String sort = 'rating',
  }) async {
    final params = <String, String>{
      'q': query,
      'service': service,
      'sort': sort,
    };
    final queryString = params.entries
        .where((e) => e.value.isNotEmpty)
        .map((e) => '${e.key}=${Uri.encodeQueryComponent(e.value)}')
        .join('&');
    final data = await _client.get('/tools/find-workshop/?$queryString');
    return (data['results'] as List<dynamic>? ?? [])
        .map((e) => WorkshopResult.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  Future<WorkshopResult> submitWorkshopReview({
    required int workshopId,
    required int rating,
    String comment = '',
  }) async {
    final data = await _client.post('/workshop/$workshopId/review/', data: {
      'rating': rating,
      'comment': comment,
    });
    final workshop = data['workshop'] as Map<String, dynamic>;
    return WorkshopResult.fromJson(workshop);
  }

  Future<Map<String, dynamic>> unitConvert({required String conversion, required double value}) async {
    return _client.post('/tools/unit-converter/', data: {'conversion': conversion, 'value': value});
  }

  Future<Map<String, dynamic>> partsMarkup({
    required int cost,
    required double markupPercent,
    required double discountPercent,
  }) async {
    return _client.post('/tools/parts-markup/', data: {
      'cost': cost,
      'markup_percent': markupPercent,
      'discount_percent': discountPercent,
    });
  }

  Future<Map<String, dynamic>> laborCost({
    required double laborHours,
    required int hourlyRate,
    required int partsTotal,
    required double taxPercent,
  }) async {
    return _client.post('/tools/labor-cost/', data: {
      'labor_hours': laborHours,
      'hourly_rate': hourlyRate,
      'parts_total': partsTotal,
      'tax_percent': taxPercent,
    });
  }

  Future<Map<String, dynamic>> oilViscosity({required String climate, required String engineType}) async {
    return _client.post('/tools/oil-viscosity/', data: {'climate': climate, 'engine_type': engineType});
  }

  Future<List<Map<String, dynamic>>> fetchObdCodes() async {
    final data = await _client.get('/tools/obd-codes/');
    return (data['codes'] as List<dynamic>? ?? []).cast<Map<String, dynamic>>();
  }

  Future<List<Map<String, dynamic>>> fetchTorqueGuide() async {
    final data = await _client.get('/tools/torque-guide/');
    return (data['items'] as List<dynamic>? ?? []).cast<Map<String, dynamic>>();
  }

  Future<Map<String, dynamic>> fetchBatteryGuide() async {
    return _client.get('/tools/battery-guide/');
  }

  Future<List<Map<String, dynamic>>> fetchWarningLights() async {
    final data = await _client.get('/tools/warning-lights/');
    return (data['lights'] as List<dynamic>? ?? []).cast<Map<String, dynamic>>();
  }

  Future<List<Map<String, dynamic>>> fetchGpsProducts() async {
    return _client.getList('/gps/products/');
  }

  Future<List<Map<String, dynamic>>> fetchGpsOrders() async {
    return _client.getList('/gps/orders/');
  }

  Future<Map<String, dynamic>> createGpsOrder(Map<String, dynamic> payload) async {
    return _client.post('/gps/orders/', data: payload);
  }
}

String mapApiError(Object e) {
  if (e is ApiException) return e.message;
  return 'خطا در انجام عملیات';
}
