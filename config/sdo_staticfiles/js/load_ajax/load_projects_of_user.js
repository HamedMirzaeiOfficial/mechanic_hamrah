$(document).ready(function () {
	$("#the_users").on("change", function (e) {
		var url = '/reports/load/projects_of_user/'
		var user_id = $(this).val();

		$.ajax({
			url: url,
			data: {
				'user_id': user_id
			},
			success: function (data) {
				console.log("Ajax Done!!")
				$("#projects").html(data);
				$('<option value="all">همه</option>').prependTo("#projects");
			},
			error: function () {
				console.log('Ajax Failed - Error500')
			},
		});
	});
});