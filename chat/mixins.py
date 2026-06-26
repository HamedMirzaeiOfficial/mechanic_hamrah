from django.http import Http404
from django.shortcuts import get_object_or_404, redirect
from .models import ChatRoom



class AccessMixin():
	def dispatch(self, request, *args, **kwargs):
		chat_room = get_object_or_404(ChatRoom, slug=kwargs['slug'])
		if request.user in chat_room.users.all(): 
			return super().dispatch(request, *args, **kwargs)
		else:
			raise Http404("You can't see this page.")
