from django.contrib import admin
from django.urls import path, include, re_path

import testcase_config.views
from api.views import showApiForm, apiHandle, getInterfaceList, getInterfaceDetail, parseSchema

urlpatterns = [
    re_path('^$', showApiForm, name='api_form_url'),
    re_path('^api_handle/$', apiHandle, name='api_handle'),
    re_path('^interface/$', getInterfaceList, name='interface'),
    re_path(r'^interface/(?P<interface_id>\d+)/$', getInterfaceDetail, name='interface_detail'),
    re_path(r'^interface/(?P<interface_id>\d+)/parser/$', parseSchema, name='interface_parser'),
    re_path(r'^interface/(?P<interface_id>\d+)/config/$', testcase_config.views.showConfig, name='interface_config'),

]

