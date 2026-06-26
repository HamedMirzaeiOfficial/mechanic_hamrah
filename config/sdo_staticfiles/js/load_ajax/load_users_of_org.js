$(document).ready(function () {
	$("#orgs").on("change", function (e) {
		var url = '/reports/load/users_of_org/'
		var org_id = $(this).val();
		console.log(org_id)

		$.ajax({
			url: url,
			data: {
				'org_id': org_id
			},
			success: function (data) {
				console.log("Ajax Done!!")
				$("#the_users").html(data);
				$('<option value="all">همه</option>').prependTo("#the_users");
			},
			error: function () {
				console.log('Ajax Failed - Error500')
			},
		});
	});
});