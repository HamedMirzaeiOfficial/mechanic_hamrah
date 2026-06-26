from django.contrib.auth import logout
from django.contrib import messages


class AdminUserMiddleWare(object):
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = request.user
        if user.is_authenticated:
            session_user_id = request.session.get('_auth_user_id')
            if str(user.id) != session_user_id:
                logout(request)
                messages.error(request, 'Session integrity error. Please login again.')
                return self.get_response(request)

            if not request.session.get('user_session_key'):
                request.session['user_session_key'] = user.get_session_auth_hash()

            if user.is_manager or user.is_main_manager or user.is_superuser:
                request.has_admin_access = True
                request.has_project_access = True
            else:
                request.has_admin_access = False
                request.has_project_access = False

            if user.is_main_manager or user.is_superuser or user.is_manager or user.is_content_creator:
                request.has_content_creator_access = True
            else:
                request.has_content_creator_access = False

        return self.get_response(request)
