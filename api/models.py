from django.db import models

from utils.base import BaseModel


class YapiProject(BaseModel):
    api_token = models.CharField('项目令牌', max_length=100)
    project_name = models.CharField('项目名称', max_length=100)
    project_id = models.IntegerField('项目id')
    uid = models.IntegerField('项目uid', null=True, blank=True)

    def __str__(self):
        return self.project_name

    class Meta:
        db_table = 'project'
        verbose_name_plural = 'yapi项目'
