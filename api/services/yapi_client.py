import requests

class YapiClient(object):
    def __init__(self, base_url):
        self.base_url = base_url
        self.session = requests.Session()

    def login(self, email, password):
        response = self.session.post(
            url=self.base_url + '/api/user/login',
            json={
                'email': email,
                'password': password
            },
            timeout=5
        )
        response.raise_for_status()
        return response.json()


    def get_project(self, token):
        response = self.session.get(
            url=self.base_url + '/api/project/get',
            params={
                'token': token
            }
        )
        response.raise_for_status()
        return response.json()

    def get_interface_list(self, project_id, token, page=1, limit=1000):
        response = self.session.get(
            url = f"{self.base_url}/api/interface/list",
            params={
                'token': token,
                'project_id': project_id,
                'page': page,
                'limit': limit
            }
        )
        response.raise_for_status()
        return response.json()

    def get_interface_detail(self, token, interface_id):
        response = self.session.get(
            url = f"{self.base_url}/api/interface/get",
            params = {
                'token': token,
                'id': interface_id
            }
        )
        response.raise_for_status()
        return response.json()