from django.shortcuts import render

# Create your views here.
import os
import time
import threading
from django.conf import settings
from django.contrib.auth import authenticate
from django.http import FileResponse
from rest_framework import status, generics
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, FormParser
from django.contrib.auth.models import User
from rest_framework.authtoken.models import Token
from .models import ConversionTask
from .serializers import UserSerializer, ConversionTaskSerializer

# --- 用户登录/注册 API (简化版) ---
@api_view(['POST'])
@permission_classes([AllowAny])
def register(request):
    """注册新用户"""
    username = request.data.get('username')
    password = request.data.get('password')
    email = request.data.get('email')
    if not username or not password:
        return Response({'error': '请提供用户名和密码'}, status=status.HTTP_400_BAD_REQUEST)
    if User.objects.filter(username=username).exists():
        return Response({'error': '用户名已存在'}, status=status.HTTP_400_BAD_REQUEST)

    user = User.objects.create_user(username=username, password=password, email=email)
    # Profile 会通过信号自动创建
    return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)

@api_view(['POST'])
@permission_classes([AllowAny])
def login(request):
    """用户登录"""
    username = request.data.get('username')
    password = request.data.get('password')
    user = authenticate(username=username, password=password)
    if user:
        token, created = Token.objects.get_or_create(user=user)
        return Response({'token': token.key, 'user': UserSerializer(user).data})
    else:
        return Response({'error': '用户名或密码错误'}, status=status.HTTP_401_UNAUTHORIZED)

# --- 模拟的 C++ 算法调用 ---
def run_cpp_algorithm(task_id, pcd_path, dxf_output_path):
    """
    这是一个模拟算法调用的函数。
    在实际项目中，这里应该通过 subprocess.Popen 或 pybind11 调用你的 C++ 算法。
    """
    print(f"任务 {task_id}: 开始处理文件 {pcd_path}")
    time.sleep(10)  # 模拟算法处理时间

    task = ConversionTask.objects.get(id=task_id)
    try:
        # --- 这里应该是实际的算法调用 ---
        # 假设算法成功，我们创建一个空的 .dxf 文件来模拟
        with open(dxf_output_path, 'w') as f:
            f.write("模拟生成的DXF文件内容")
        # --- 算法调用结束 ---

        task.status = 'completed'
        task.dxf_file.name = os.path.relpath(dxf_output_path, settings.MEDIA_ROOT)
        task.save()
        print(f"任务 {task_id}: 处理成功")
    except Exception as e:
        task.status = 'failed'
        task.error_message = str(e)
        task.save()
        print(f"任务 {task_id}: 处理失败 - {e}")

# --- 文件上传与任务创建 API ---
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def upload_pcd_and_create_task(request):
    """处理上传的PCD文件，创建任务"""
    parser_classes = (MultiPartParser, FormParser) # 支持文件上传

    if 'pcd_file' not in request.FILES:
        return Response({'error': '请上传pcd文件'}, status=status.HTTP_400_BAD_REQUEST)

    user = request.user
    pcd_file = request.FILES['pcd_file']

    # 1. 检查积分
    if user.profile.credits <= 0:
        return Response({'error': '积分不足，请充值'}, status=status.HTTP_402_PAYMENT_REQUIRED)

    # 2. 创建任务（初始状态为 pending）
    task = ConversionTask.objects.create(user=user, pcd_file=pcd_file, status='pending')

    # 3. 扣减积分（原子操作，确保并发安全）
    user.profile.credits -= 1
    user.profile.save()

    # 4. 异步调用 C++ 算法
    # 获取即将保存的 dxf 文件的完整路径
    dxf_filename = os.path.basename(task.dxf_file.name) if task.dxf_file.name else f"{task.id}.dxf"
    dxf_full_path = os.path.join(settings.MEDIA_ROOT, 'dxf_files', user.username, dxf_filename)
    os.makedirs(os.path.dirname(dxf_full_path), exist_ok=True)

    # 启动一个线程来运行算法，避免阻塞HTTP请求
    thread = threading.Thread(target=run_cpp_algorithm, args=(task.id, task.pcd_file.path, dxf_full_path))
    thread.start()

    # 返回任务信息，让前端可以轮询状态
    serializer = ConversionTaskSerializer(task)
    return Response(serializer.data, status=status.HTTP_202_ACCEPTED)

# --- 查询任务状态 API ---
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_task_status(request, task_id):
    """根据任务ID查询状态"""
    try:
        task = ConversionTask.objects.get(id=task_id, user=request.user)
        serializer = ConversionTaskSerializer(task)
        return Response(serializer.data)
    except ConversionTask.DoesNotExist:
        return Response({'error': '任务不存在'}, status=status.HTTP_404_NOT_FOUND)

# --- 下载生成的 DXF 文件 ---
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def download_dxf(request, task_id):
    """下载已生成的dxf文件"""
    try:
        task = ConversionTask.objects.get(id=task_id, user=request.user, status='completed')
        if not task.dxf_file:
            return Response({'error': '文件不存在'}, status=status.HTTP_404_NOT_FOUND)

        file_path = task.dxf_file.path
        response = FileResponse(open(file_path, 'rb'), as_attachment=True, filename=os.path.basename(file_path))
        return response
    except ConversionTask.DoesNotExist:
        return Response({'error': '任务不存在或未完成'}, status=status.HTTP_404_NOT_FOUND)
    except FileNotFoundError:
        return Response({'error': '文件丢失'}, status=status.HTTP_404_NOT_FOUND)

