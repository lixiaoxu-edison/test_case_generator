from django.contrib import admin
from django.urls import path, include, re_path

from api.views import showApiForm, apiHandle, getInterfaceList, getInterfaceDetail

urlpatterns = [
    re_path('^$', showApiForm, name='api_form_url'),
    re_path('^api_handle/$', apiHandle, name='api_handle'),
    re_path('^interface/$', getInterfaceList, name='interface'),
    re_path(r'^interface/(?P<interface_id>\d+)/$', getInterfaceDetail, name='interface_detail'),
]

