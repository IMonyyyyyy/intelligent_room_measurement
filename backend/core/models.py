from django.db import models

# Create your models here.

from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver

class Profile(models.Model):
    """扩展用户模型，增加积分字段"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    credits = models.IntegerField('剩余次数', default=0) # 初始积分为0

    def __str__(self):
        return f'{self.user.username} - {self.credits} credits'

# 信号：当 User 被创建时，自动创建对应的 Profile
@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        Profile.objects.create(user=instance)

@receiver(post_save, sender=User)
def save_user_profile(sender, instance, **kwargs):
    instance.profile.save()

import os
import uuid
from django.utils import timezone

def pcd_file_path(instance, filename):
    """上传的pcd文件保存路径"""
    return f'pcd_files/{instance.user.username}/{uuid.uuid4().hex}_{filename}'

def dxf_file_path(instance, filename):
    """生成的dxf文件保存路径"""
    return f'dxf_files/{instance.user.username}/{uuid.uuid4().hex}_{filename}'

class ConversionTask(models.Model):
    """点云转换任务"""
    STATUS_CHOICES = (
        ('pending', '等待中'),
        ('processing', '处理中'),
        ('completed', '已完成'),
        ('failed', '失败'),
    )
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='tasks')
    pcd_file = models.FileField('点云文件', upload_to=pcd_file_path)
    dxf_file = models.FileField('CAD文件', upload_to=dxf_file_path, blank=True, null=True)
    status = models.CharField('状态', max_length=20, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)
    error_message = models.TextField('错误信息', blank=True)

    def __str__(self):
        return f"{self.user.username} - {self.id} - {self.status}"



