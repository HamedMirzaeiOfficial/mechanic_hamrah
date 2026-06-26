$(document).ready(function () {
	function getProjectStatusEl($projectSelect) {
		var $status = $projectSelect.closest('.modern-form-group').find('[data-project-financial-status]').first();
		if (!$status.length) {
			$status = $projectSelect.closest('.tasks-top-filters').find('[data-project-financial-status]').first();
		}
		if (!$status.length) {
			$status = $projectSelect.closest('.modern-form-group').find('[data-project-loss-warning]').first();
		}
		return $status;
	}

	function setProjectLossWarning($projectSelect, isLoss) {
		var $status = getProjectStatusEl($projectSelect);
		if (!$status.length) return;
		if (!isLoss) {
			$status.removeClass('is-visible is-loss is-profit').text('');
			return;
		}
		$status
			.removeClass('is-profit')
			.addClass('is-visible is-loss')
			.text('این پروژه در ضرر و زیان قرار دارد و ممکن است تسک های آن توسط مدیر تایید نگردد.');
	}

	function fetchProjectMeta($projectSelect, projectId) {
		$.ajax({
			url: '/work/tasks/project-meta/',
			data: { 'project_id': projectId },
			success: function (data) {
				var $form = $projectSelect.closest('form');
				var $assigned = $form.find("select[name='assigned_to']").first();
				if ($assigned.length && typeof data.users !== 'undefined') {
					$assigned.html(data.users || '<option></option>');
					$assigned.trigger('change.select2');
				}
				setProjectLossWarning($projectSelect, !!data.project_is_loss_warning);
			},
			error: function () {
				setProjectLossWarning($projectSelect, false);
			},
		});
	}

	$(document).on("change select2:select select2:unselect", "#todo_list, [id^='project_']", function () {
		var $projectSelect = $(this);
		var projectVal = $projectSelect.val();

		if (projectVal && String(projectVal) !== '0') {
			fetchProjectMeta($projectSelect, projectVal);
		} else {
			setProjectLossWarning($projectSelect, false);
		}
	});

	function getSearchParams(k){
		var p={};
		location.search.replace(/[?&]+([^=&]+)=([^&]*)/gi,function(s,k,v){p[k]=v})
		return k?p[k]:p;
	   }

	var project_val = getSearchParams('project');
	if (project_val!= null){
		fetchProjectMeta($("select[name='project']").first(), project_val);
	}
});