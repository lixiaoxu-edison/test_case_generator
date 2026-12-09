import json

from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import render
import requests

from api.models import YapiProject
from api.services.yapi_client import YapiClient
from api.services.yapi_schema_parser import YapiSchemaParser
from utils.session_manage import YapiSessionManager
from config import settings
from api.api_exceptions import YapiLoginError, YapiProjectError, YapiSessionError, SchemaDoesNotExist, SchemaParseError

url = settings.YAPI_BASE_URL


def showApiForm(request: HttpRequest):
    return render(request, 'api/api_form.html')


def apiHandle(request: HttpRequest):
    if request.method == 'POST':
        yapi_client = YapiClient(url)
        try:
            api_token = request.POST.get('api_token') or settings.PROJECT_TOKEN
            yapi_email = request.POST.get('yapi_email') or settings.YAPI_EMAIL
            yapi_password = request.POST.get('yapi_password') or settings.YAPI_PASSWORD

            login_response = yapi_client.login(yapi_email, yapi_password)
            if login_response.get('errcode') != 0:
                raise YapiLoginError(f'登录失败：{login_response.get('errmsg')}')

            project_response = yapi_client.get_project(api_token)
            if project_response.get('errcode') != 0:
                raise YapiProjectError(f'项目信息获取失败：{project_response.get('errmsg')}')

            YapiSessionManager.clear(request)
            YapiSessionManager.save(yapi_client, request)
            project, created = YapiProject.objects.update_or_create(
                project_id=project_response.get('data').get('_id'),
                defaults={
                    'project_name': project_response.get('data').get('name'),
                    'uid': project_response.get('data').get('uid'),
                    'api_token': api_token,
                    'project_id': project_response.get('data').get('_id')
                }

            )
            if created:
                print('数据库中无该项目，已新建')
            request.session['project_id'] = project.id


        except YapiSessionError as e:
            return render(request, 'api/api_handle.html', {
                'errmsg': f'{e}'
            })
        except YapiLoginError as e:
            return render(request, 'api/api_handle.html', {
                'errmsg': f'{e}'
            })
        except requests.HTTPError as e:
            return render(request, 'api/api_handle.html', {
                'errmsg': f'http请求失败：{e}'
            })
        except Exception as e:
            return render(request, 'api/api_handle.html', {
                'errmsg': f'{e}'
            })
        return render(request, 'api/api_handle.html')
    else:
        return render(request, 'api/api_handle.html', {
            'errmsg': '非POST请求Method'
        })


def getInterfaceList(request: HttpRequest):
    if request.method != 'GET':
        return render(request, 'api/interface_list.html', {
            'errmsg': '非GET请求'
        })

    yapi_client = YapiClient(url)
    try:
        id = request.session.get('project_id')
        project = YapiProject.objects.get(id=id)
        YapiSessionManager.load(yapi_client, request)
        interface_response = yapi_client.get_interface_list(
            project_id=project.project_id,
            token=project.api_token
        )
        api_list = interface_response.get('data', {}).get('list', []) or None
        if api_list:
            for api in api_list:
                api['id'] = api['_id']

    except YapiProject.DoesNotExist:
        return render(request, 'api/interface_list.html', {
            'errmsg': '数据库中无该项目，接口列表获取失败'
        })
    except YapiSessionError as e:
        return render(request, 'api/interface_list.html', {
            'errmsg': f'{e}'
        })
    except Exception as e:
        return render(request, 'api/interface_list.html', {
            'errmsg': f'{e}'
        })

    return render(request, 'api/interface_list.html', {'res':interface_response})

def getInterfaceDetail(request: HttpRequest, interface_id: str):
    if request.method != 'GET':
        return JsonResponse({'errmsg': '非GET请求，接口详情获取失败'}, status=400)
    yapi_client = YapiClient(url)
    try:
        interface_id = int(interface_id)
        id = request.session.get('project_id')
        project = YapiProject.objects.get(id=id)
        YapiSessionManager.load(yapi_client, request)
        interface_response = yapi_client.get_interface_detail(
            token=project.api_token,
            interface_id=interface_id
        )
    except (ValueError, TypeError) as e:
        return JsonResponse({'errmsg': f'接口id参数错误: {e}'}, status=400)
    except YapiProject.DoesNotExist:
        return JsonResponse({'errmsg': '数据库中无该项目，接口详情获取失败'}, status=403)
    except YapiSessionError as e:
        return JsonResponse({'errmsg': f'{e}'}, status=401)
    except Exception as e:
        return JsonResponse({'errmsg': f"{e}"}, status=500)
    return JsonResponse({'res': interface_response}, status=200)

def parseSchema(request: HttpRequest, interface_id: str):
    if request.method != 'POST':
        return JsonResponse({'errmsg': '非POST请求'}, status=405)
    try:
        interface_data = json.loads(request.body)
        if interface_data:
            parse_result = YapiSchemaParser.parse(interface_data)
        else:
            raise SchemaDoesNotExist
    except json.JSONDecodeError:
        return JsonResponse({'errmsg': '非JSON格式'}, status=400)
    except SchemaParseError as e:
        return JsonResponse({'errmsg': f'{e}'}, status=401)
    except SchemaDoesNotExist:
        return JsonResponse({'errmsg': "schema为空"}, status=400)
    except Exception as e:
        return JsonResponse({'errmsg': f"{e}"}, status=500)
    return JsonResponse(
        {'code': 0, 'message': parse_result}, status=201
    )
