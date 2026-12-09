from django.http import HttpRequest
from django.shortcuts import render

# Create your views here.
def showConfig(request:HttpRequest, interface_id):
    return render(request, 'testcase_config/testcase_config.html')