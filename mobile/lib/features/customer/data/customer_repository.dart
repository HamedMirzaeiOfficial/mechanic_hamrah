import '../../../core/network/api_client.dart';
import '../../auth/providers/auth_provider.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

final customerRepositoryProvider = Provider<CustomerRepository>((ref) {
  return CustomerRepository(apiClient: ref.watch(apiClientProvider));
});

class CustomerRepository {
  CustomerRepository({required this.apiClient});

  final ApiClient apiClient;

  Future<List<Map<String, dynamic>>> fetchVehicles() async {
    final data = await apiClient.get('/me/vehicles/');
    return (data['vehicles'] as List<dynamic>? ?? [])
        .map((e) => Map<String, dynamic>.from(e as Map))
        .toList();
  }

  Future<Map<String, dynamic>> createVehicle(Map<String, dynamic> payload) async {
    return apiClient.post('/me/vehicles/', data: payload);
  }

  Future<Map<String, dynamic>> updateVehicle(int id, Map<String, dynamic> payload) async {
    return apiClient.patch('/me/vehicles/$id/', data: payload);
  }

  Future<List<Map<String, dynamic>>> fetchServiceBook() async {
    final data = await apiClient.get('/me/service-book/');
    return (data['entries'] as List<dynamic>? ?? [])
        .map((e) => Map<String, dynamic>.from(e as Map))
        .toList();
  }

  Future<List<Map<String, dynamic>>> fetchAppointments() async {
    final data = await apiClient.get('/me/appointments/');
    return (data['appointments'] as List<dynamic>? ?? [])
        .map((e) => Map<String, dynamic>.from(e as Map))
        .toList();
  }

  Future<Map<String, dynamic>> bookAppointment(Map<String, dynamic> payload) async {
    return apiClient.post('/me/appointments/', data: payload);
  }

  Future<Map<String, dynamic>> cancelAppointment(int id) async {
    return apiClient.post('/me/appointments/$id/cancel/');
  }
}
