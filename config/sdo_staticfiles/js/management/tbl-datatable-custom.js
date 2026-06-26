'use strict';
$(document).ready(function() {
	// ------------------------------- Users -------------------------------
    $('#users').DataTable({
       

		"language": {
			"decimal": "",
			"emptyTable": "هیچ کاربری یافت نشد!",
			"info": "_END_  کاربر",
			"infoEmpty": "0 کاربر",
			"infoFiltered": "(فیلترشده بین _MAX_ کاربر)",
			"infoPostFix": "",
			"thousands": ",",
			"lengthMenu": "نمایش: _MENU_ ",
			"loadingRecords": "درحال بارگذاری ...",
			"processing": "درحال پردازش ...",
			"search": 'جستجو:',
			// "searchPlaceholder": "جست و جو کنید",
			"zeroRecords": "هیچ کاربری یافت نشد!",
			"paginate": {
				"first": "اولین",
				"last": "آخرین",
				"next": "بعدی",
				"previous": "قبلی"
			},
			"aria": {
				"sortAscending": ": activate to sort column ascending",
				"sortDescending": ": activate to sort column descending"
			}
		},
		"order": [],
		"bPaginate": true,
		"bInfo": true,
		"stripeClasses": [],
		"lengthMenu": [
			[5, 20, 50, 100, -1],
			[5, 20, 50, 100, "همه"]
		],
		"pageLength": 50,
    });

	// ------------------------------- Users -------------------------------
    $('#custom_full_table').DataTable({
        responsive: {
            details: {
                display: $.fn.dataTable.Responsive.display.modal({
                    header: function(row) {
                        var data = row.data();
                        return 'جزئیات ' + data[1] + ' ' + data[2];
                    }
                }),
                renderer: $.fn.dataTable.Responsive.renderer.tableAll({
                    tableClass: 'table'
                })
            }
        },

		"language": {
			"decimal": "",
			"emptyTable": "هیچ موردی یافت نشد!",
			"info": "_END_  مورد",
			"infoEmpty": "0 مورد",
			"infoFiltered": "(فیلترشده بین _MAX_ مورد)",
			"infoPostFix": "",
			"thousands": ",",
			"lengthMenu": "نمایش: _MENU_ ",
			"loadingRecords": "درحال بارگذاری ...",
			"processing": "درحال پردازش ...",
			"search": 'جستجو:',
			// "searchPlaceholder": "جست و جو کنید",
			"zeroRecords": "هیچ موردی یافت نشد!",
			"paginate": {
				"first": "اولین",
				"last": "آخرین",
				"next": "بعدی",
				"previous": "قبلی"
			},
			"aria": {
				"sortAscending": ": activate to sort column ascending",
				"sortDescending": ": activate to sort column descending"
			}
		},
		"order": [],
		"bPaginate": true,
		"bInfo": true,
		"stripeClasses": [],
		"lengthMenu": [
			[5, 20, 50, 100, -1],
			[5, 20, 50, 100, "همه"]
		],
		"pageLength": 50,
		
    });



	$('#custom_e_table').DataTable({
        responsive: {
            details: {
                display: $.fn.dataTable.Responsive.display.modal({
                    header: function(row) {
                        var data = row.data();
                        return 'مشخصات کامل';
                    }
                }),
                renderer: $.fn.dataTable.Responsive.renderer.tableAll( {
                    tableClass: 'table'
                } )
            }
        },

		"language": {
			"decimal": "",
			"emptyTable": "هیچ موردی یافت نشد!",
			"info": "_END_ مورد در این صفحه",
			"infoEmpty": "0 مورد",
			"infoFiltered": "(فیلترشده بین _MAX_ مورد)",
			"infoPostFix": "",
			"thousands": ",",
			"lengthMenu": "نمایش: _MENU_ ",
			"loadingRecords": "درحال بارگذاری ...",
			"processing": "درحال پردازش ...",
			"search": '',
			"searchPlaceholder": 'جستجو دراین صفحه ...',
			// "searchPlaceholder": "جست و جو کنید",
			"zeroRecords": "هیچ موردی یافت نشد!",
			"paginate": {
				"first": "اولین",
				"last": "آخرین",
				"next": "بعدی",
				"previous": "قبلی"
			},
			"aria": {
				"sortAscending": ": activate to sort column ascending",
				"sortDescending": ": activate to sort column descending"
			}
		},
		"order": [],
		"bPaginate": false,
		"bInfo": true,
		"stripeClasses": [],
		"bFilter": false,
		"ordering": false
		
    });


	var t = $('#custom_sortable_table').DataTable({
        responsive: {
            details: {
                display: $.fn.dataTable.Responsive.display.modal({
                    header: function(row) {
                        var data = row.data();
                        return 'جزئیات کامل';
                    }
                }),
                renderer: $.fn.dataTable.Responsive.renderer.tableAll({
                    tableClass: 'table'
				})
				
            }
        },

		// scrollResize: true,
		// scrollY: '50vh',
		// scrollCollapse: true,
		// paging: false,

		dom: 'Bfrtip',
        colReorder: true,
        buttons: [{
			extend: 'colvis',
			text: ' <i class="feather icon-grid icon_padding m-0"></i> انتخاب ستون‌ها<span class="glyphicon glyphicon-download-alt" aria-hidden="true"></span>'

		}],

		"language": {
			"decimal": "",
			"emptyTable": "هیچ موردی یافت نشد!",
			"info": "_END_ مورد در این صفحه",
			"infoEmpty": "0 مورد",
			"infoFiltered": "(فیلترشده بین _MAX_ مورد)",
			"infoPostFix": "",
			"thousands": ",",
			"lengthMenu": "نمایش: _MENU_ ",
			"loadingRecords": "درحال بارگذاری ...",
			"processing": "درحال پردازش ...",
			"search": '',
			"searchPlaceholder": 'جستجو در لحظه ...',
			// "searchPlaceholder": "جست و جو کنید",
			"zeroRecords": "هیچ موردی یافت نشد!",
			"paginate": {
				"first": "اولین",
				"last": "آخرین",
				"next": "بعدی",
				"previous": "قبلی"
			},
			"aria": {
				"sortAscending": ": activate to sort column ascending",
				"sortDescending": ": activate to sort column descending"
			}
		},
		"order": [],
		"bPaginate": false,
		"bInfo": false,
		"stripeClasses": [],
		"bFilter": true,
		"ordering": true,
		fixedHeader: true,

		columnDefs: [
			{ orderable: false, targets: 0 }
		  ],
		
    });

	var t = $('.custom_report_table').DataTable({
        "language": {
			"decimal": "",
			"emptyTable": "هیچ موردی یافت نشد!",
			"info": "_END_  مورد",
			"infoEmpty": "0 مورد",
			"infoFiltered": "(فیلترشده بین _MAX_ مورد)",
			"infoPostFix": "",
			"thousands": ",",
			"lengthMenu": "نمایش: _MENU_ ",
			"loadingRecords": "درحال بارگذاری ...",
			"processing": "درحال پردازش ...",
			"search": 'جستجو:',
			// "searchPlaceholder": "جست و جو کنید",
			"zeroRecords": "هیچ موردی یافت نشد!",
			"paginate": {
				"first": "اولین",
				"last": "آخرین",
				"next": "بعدی",
				"previous": "قبلی"
			},
			"aria": {
				"sortAscending": ": activate to sort column ascending",
				"sortDescending": ": activate to sort column descending"
			}
		},
		"order": [],
		"bPaginate": false,
		"bInfo": false,
		"stripeClasses": [],
		"lengthMenu": [
			
		],
		"pageLength": 50
	});
});