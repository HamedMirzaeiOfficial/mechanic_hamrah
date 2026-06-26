from django import forms
from .models import ChatRoom
from accounts.models import User

class CreateChatRoomForm(forms.Form):
    name = forms.CharField(max_length=100, label='نام گروه')
    selected_usernames = forms.ModelMultipleChoiceField(queryset=User.objects.none(), label='انتخاب اعضای گروه')


    def __init__(self, *args, **kwargs):
        current_user = kwargs.pop('current_user', None)  # Get the current user from kwargs
        super().__init__(*args, **kwargs)

        # Exclude the current user from the queryset
        if current_user:
            user_obj = User.objects.get(username=current_user)
            self.fields['selected_usernames'].queryset = User.objects.filter(org=user_obj.org).exclude(username=current_user)
    

class CreatePrivateChatForm(forms.Form):
    selceted_username = forms.CharField(max_length=100, widget=forms.HiddenInput())


class AddUserToGroupForm(forms.Form):
    room_slug = forms.CharField(max_length=100, widget=forms.HiddenInput())
    selected_usernames = forms.ModelMultipleChoiceField(queryset=User.objects.all(), label='')

    def __init__(self, *args, **kwargs):
        current_user = kwargs.pop('current_user', None)  # Get the current user from kwargs
        super().__init__(*args, **kwargs)

        # Exclude the current user from the queryset
        if current_user:
            self.fields['selected_usernames'].queryset = User.objects.exclude(username=current_user)


class RemoveUserFromGroupForm(forms.Form):
    room = forms.CharField(max_length=100, widget=forms.HiddenInput())
    selected_users = forms.ModelMultipleChoiceField(queryset=User.objects.none(), label='')

    def __init__(self, room_slug, *args, **kwargs):
        super().__init__(*args, **kwargs)

        chat_room = ChatRoom.objects.get(slug=room_slug)
        self.fields['selected_users'].queryset = chat_room.users.all()
