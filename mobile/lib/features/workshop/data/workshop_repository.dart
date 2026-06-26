import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_client.dart';
import '../../auth/providers/auth_provider.dart';

final workshopRepositoryProvider = Provider<WorkshopRepository>((ref) {
  return WorkshopRepository(apiClient: ref.watch(apiClientProvider));
});

class WorkshopRepository {
  WorkshopRepository({required this.apiClient});

  final ApiClient apiClient;

  Future<List<Map<String, dynamic>>> fetchCustomers() async {
    final data = await apiClient.get('/workshop/customers/');
    return (data['customers'] as List<dynamic>? ?? [])
        .map((e) => Map<String, dynamic>.from(e as Map))
        .toList();
  }

  Future<Map<String, dynamic>> createCustomer(Map<String, dynamic> payload) async {
    return apiClient.post('/workshop/customers/', data: payload);
  }

  Future<List<Map<String, dynamic>>> fetchInvoices() async {
    final data = await apiClient.get('/workshop/invoices/');
    return (data['invoices'] as List<dynamic>? ?? [])
        .map((e) => Map<String, dynamic>.from(e as Map))
        .toList();
  }

  Future<Map<String, dynamic>> createInvoice(Map<String, dynamic> payload) async {
    return apiClient.post('/workshop/invoices/', data: payload);
  }

  Future<List<Map<String, dynamic>>> fetchVehicles() async {
    final data = await apiClient.get('/workshop/vehicles/');
    return (data['vehicles'] as List<dynamic>? ?? [])
        .map((e) => Map<String, dynamic>.from(e as Map))
        .toList();
  }

  Future<List<Map<String, dynamic>>> fetchReminders() async {
    final data = await apiClient.get('/workshop/reminders/');
    return (data['reminders'] as List<dynamic>? ?? [])
        .map((e) => Map<String, dynamic>.from(e as Map))
        .toList();
  }

  Future<Map<String, dynamic>> createReminder(Map<String, dynamic> payload) async {
    return apiClient.post('/workshop/reminders/', data: payload);
  }

  Future<Map<String, dynamic>> updateReminder(int id, Map<String, dynamic> payload) async {
    return apiClient.patch('/workshop/reminders/$id/', data: payload);
  }

  Future<List<Map<String, dynamic>>> fetchAppointments() async {
    final data = await apiClient.get('/workshop/appointments/');
    return (data['appointments'] as List<dynamic>? ?? [])
        .map((e) => Map<String, dynamic>.from(e as Map))
        .toList();
  }

  Future<Map<String, dynamic>> updateAppointmentStatus(int id, String status, {String? notes}) async {
    return apiClient.patch('/workshop/appointments/$id/', data: {
      'status': status,
      if (notes != null) 'workshop_notes': notes,
    });
  }

  Future<Map<String, dynamic>> fetchAccounting({String period = 'month'}) async {
    return apiClient.get('/workshop/accounting/?period=$period');
  }

  Future<Map<String, dynamic>> fetchSmsQuota() async {
    return apiClient.get('/workshop/sms/quota/');
  }

  Future<Map<String, dynamic>> sendSms(Map<String, dynamic> payload) async {
    return apiClient.post('/workshop/sms/send/', data: payload);
  }

  Future<Map<String, dynamic>> fetchSettings() async {
    return apiClient.get('/workshop/settings/');
  }

  Future<Map<String, dynamic>> updateSettings(Map<String, dynamic> payload) async {
    return apiClient.patch('/workshop/settings/', data: payload);
  }

  Future<Map<String, dynamic>> createVehicle(Map<String, dynamic> payload) async {
    return apiClient.post('/workshop/vehicles/', data: payload);
  }

  Future<Map<String, dynamic>> featuredUpgrade() async {
    return apiClient.post('/workshop/featured-upgrade/');
  }

  String invoicePdfUrl(int invoiceId) {
    final base = apiClient.dio.options.baseUrl;
    return '$base/workshop/invoices/$invoiceId/pdf/';
  }
}
