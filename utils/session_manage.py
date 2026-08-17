import requests
from django.http import HttpRequest
from api.api_exceptions import YapiSessionError

class YapiSessionManager(object):

    @classmethod
    def save(cls, client, request: HttpRequest):
        try:
            cookies = requests.utils.dict_from_cookiejar(
                client.session.cookies
            )
            if not cookies:
                raise YapiSessionError('Yapi登录成功，但是获取yapi session失败.')
            request.session['yapi_cookies'] = cookies

        except YapiSessionError:
            raise
        except Exception as e:
            raise YapiSessionError('session保存失败!') from e


    @classmethod
    def load(cls, client, request: HttpRequest):
        try:
            if not client.session.cookies:
                cookies = request.session.get('yapi_cookies') or {}
                if cookies:
                    cookiejar = requests.utils.cookiejar_from_dict(cookies)
                    client.session.cookies.update(cookiejar)
                else:
                    raise YapiSessionError('数据库中的session获取失败！')
            else:
                raise YapiSessionError('yapi cookies已存在，恢复失败！')
        except YapiSessionError:
            raise
        except Exception as e:
            raise YapiSessionError('session重载失败！') from e

    @classmethod
    def clear(cls, request:HttpRequest):
        try:
            request.session.flush()
        except Exception as e:
            raise YapiSessionError('session清除失败。') from e
