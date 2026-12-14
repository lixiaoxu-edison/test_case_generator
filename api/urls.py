from django.urls import re_path

import testcase_config.views
from api.views import (
    apiHandle,
    getInterfaceDetail,
    getInterfaceList,
    parseSchema,
    showApiForm,
)

urlpatterns = [
    re_path(r'^$', showApiForm, name='api_form_url'),
    re_path(r'^api_handle/$', apiHandle, name='api_handle'),
    re_path(r'^interface/$', getInterfaceList, name='interface'),
    re_path(
        r'^interface/(?P<interface_id>\d+)/$',
        getInterfaceDetail,
        name='interface_detail',
    ),
    re_path(
        r'^interface/(?P<interface_id>\d+)/parser/$',
        parseSchema,
        name='interface_parser',
    ),
    re_path(
        r'^interface/(?P<interface_id>\d+)/config/$',
        testcase_config.views.showConfig,
        name='interface_config',
    ),
]
