import os
import json
import time
import threading
import uuid
import logging
from datetime import datetime
from flask import Flask, jsonify, request, send_file, send_from_directory, session
from flask_cors import CORS
from werkzeug.utils import secure_filename
import shutil
from typing import Dict

# 导入自定义模块
from models import db_manager, user_manager, history_manager

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 初始化应用
app = Flask(__name__, static_folder='static', static_url_path='/static')
app.secret_key = 'your-secret-key-change-in-production'
CORS(app)

# 配置应用
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['RESULT_FOLDER'] = 'results'

# 创建必要的目录
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(app.config['RESULT_FOLDER'], exist_ok=True)

# 任务开始时间记录
TASK_START_TIME: Dict[str, float] = {}
# 定制化任务记录
CUSTOM_TASKS: Dict[str, Dict[str, float]] = {}

#演示资源目录与文件名
DEMO_STATIC_ROOT = os.path.join('static', '初版前端', '最新')
DEMO_IMAGES_DIR = os.path.join(DEMO_STATIC_ROOT, 'demo_images')
SOURCE_IMAGES_DIR = os.path.join(DEMO_STATIC_ROOT, 'images')
BLIP_DEMO_FILES = ['em1.jpg', 'em2.jpg']
IPADAPTER_DEMO_FILES = ['eme1.png', 'eme2.png']

def ensure_demo_assets():
    try:
        os.makedirs(DEMO_IMAGES_DIR, exist_ok=True)
        # 确保BLIP与IP-Adapter演示图片存在于 demo_images 下
        for fname in BLIP_DEMO_FILES + IPADAPTER_DEMO_FILES:
            src = os.path.join(SOURCE_IMAGES_DIR, fname)
            dst = os.path.join(DEMO_IMAGES_DIR, fname)
            if os.path.exists(src) and not os.path.exists(dst):
                shutil.copy2(src, dst)
    except Exception as e:
        logger.warning(f"准备演示资源失败: {e}")

# 初始化时准备一次演示资源
ensure_demo_assets()

DEMO_MODE = True
DEMO_WAIT_TIME = 32
DEMO_FIXED_IMAGE = 'static/初版前端/最新/测试可用图像/1.png'
DEMO_RESULT_IMAGE = 'static/初版前端/最新/demo_images/noised_results.png'

def allowed_file(filename):
    """检查文件类型是否允许"""
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'bmp'}
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# 基础路由
@app.route('/')
def index():
    return send_from_directory('static/初版前端/最新', 'home.html')

@app.route('/main')
def main_page():
    return send_from_directory('static/初版前端/最新', 'main6.20.html')


@app.route('/images/<path:filename>')
def serve_images(filename):
    """服务图片文件"""
    try:
        # 使用绝对路径
        images_dir = os.path.join(os.getcwd(), 'static', '初版前端', '最新', 'images')
        return send_from_directory(images_dir, filename)
    except Exception as e:
        logger.error(f"图片服务失败: {e}")
        return jsonify({'status': 'error', 'message': '图片不存在'}), 404

@app.route('/video/<filename>')
def serve_video(filename):
    """服务视频文件"""
    try:
        # 使用绝对路径
        video_dir = os.path.join(os.getcwd(), 'static', '初版前端', '最新')
        video_path = os.path.join(video_dir, filename)
        
        # 检查文件是否存在
        if not os.path.exists(video_path):
            logger.error(f"视频文件不存在: {video_path}")
            return jsonify({'status': 'error', 'message': '视频文件不存在'}), 404
        
        # 设置正确的MIME类型
        from flask import Response
        import mimetypes
        
        def generate():
            with open(video_path, 'rb') as f:
                data = f.read(1024)
                while data:
                    yield data
                    data = f.read(1024)
        
        # 获取文件大小
        file_size = os.path.getsize(video_path)
        
        return Response(generate(), 
                       mimetype='video/mp4',
                       headers={
                           'Content-Length': str(file_size),
                           'Accept-Ranges': 'bytes',
                           'Cache-Control': 'no-cache'
                       })
    except Exception as e:
        logger.error(f"视频服务失败: {e}")
        return jsonify({'status': 'error', 'message': f'视频服务失败: {str(e)}'}), 500

@app.route('/test-video')
def test_video():
    """测试视频文件是否可以访问"""
    try:
        video_path = os.path.join(os.getcwd(), 'static', '初版前端', '最新', 'demo-video.mp4')
        if os.path.exists(video_path):
            file_size = os.path.getsize(video_path)
            return jsonify({
                'status': 'success',
                'message': '视频文件存在',
                'path': video_path,
                'size': file_size,
                'video_url': '/video/demo-video.mp4'
            })
        else:
            return jsonify({
                'status': 'error',
                'message': '视频文件不存在',
                'path': video_path
            })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'测试失败: {str(e)}'
        })

@app.route('/usage-guide')
def usage_guide():
    return send_from_directory('static/初版前端/最新', 'usage-guide.html')

# 认证相关路由
@app.route('/api/auth/register', methods=['POST'])
def register():
    """用户注册"""
    try:
        data = request.get_json()
        email = data.get('email')
        password = data.get('password')
        username = data.get('username')
        
        if not email or not password:
            return jsonify({'status': 'error', 'message': '邮箱和密码不能为空'})
        
        result = user_manager.create_user(email, password, username)
        
        if result.get('success'):
            return jsonify({'status': 'success', 'message': '注册成功'})
        else:
            return jsonify({'status': 'error', 'message': result.get('error', '注册失败')})
            
    except Exception as e:
        logger.error(f"注册失败: {e}")
        return jsonify({'status': 'error', 'message': '注册失败'})

@app.route('/api/auth/login', methods=['POST'])
def login():
    """用户登录"""
    try:
        data = request.get_json()
        email = data.get('email')
        password = data.get('password')
        
        if not email or not password:
            return jsonify({'status': 'error', 'message': '邮箱和密码不能为空'})
        
        result = user_manager.authenticate_user(email, password)
        
        if result.get('success'):
            session['user_id'] = result['user_id']
            session['username'] = result.get('username')
            return jsonify({
                'status': 'success',
                'message': '登录成功',
                'data': {
                    'user_id': result['user_id'],
                    'username': result.get('username'),
                    'email': email
                }
            })
        else:
            return jsonify({'status': 'error', 'message': result.get('error', '邮箱或密码错误')})
            
    except Exception as e:
        logger.error(f"登录失败: {e}")
        return jsonify({'status': 'error', 'message': '登录失败'})

@app.route('/api/auth/logout', methods=['POST'])
def logout():
    """用户登出"""
    session.clear()
    return jsonify({'status': 'success', 'message': '登出成功'})

@app.route('/api/auth/check', methods=['GET'])
def check_auth():
    """检查用户认证状态"""
    user_id = session.get('user_id')
    username = session.get('username')
    
    if user_id and username:
        return jsonify({
            'status': 'success',
            'authenticated': True,
            'user_id': user_id,
            'username': username
        })
    else:
        return jsonify({
            'status': 'success',
            'authenticated': False
        })


# 健康检查
@app.route('/api/health', methods=['GET'])
def health_check():
    """健康检查"""
    return jsonify({
        'status': 'success',
        'message': '服务正常运行',
        'demo_mode': DEMO_MODE,
        'timestamp': datetime.now().isoformat()
    })

# 模型信息
@app.route('/api/models', methods=['GET'])
def get_available_models():
    """获取可用模型信息"""
    models = {
        'ip_adapter': {
            'name': 'IP-Adapter',
            'description': '图像个性化适配器',
            'status': 'available',
            'demo_mode': True
        },
        'similarity': {
            'name': '相似度计算',
            'description': '图像相似度分析',
            'status': 'available',
            'demo_mode': True
        }
    }
    
    return jsonify({
        'status': 'success',
        'models': models
    })

# 文件下载
@app.route('/api/download/<file_type>/<filename>')
def download_file(file_type, filename):
    """下载文件"""
    try:
        if file_type == 'result':
            file_path = os.path.join(app.config['RESULT_FOLDER'], filename)
        elif file_type == 'upload':
            file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        else:
            return jsonify({'status': 'error', 'message': '无效的文件类型'})
        
        if os.path.exists(file_path):
            return send_file(file_path, as_attachment=True)
        else:
            return jsonify({'status': 'error', 'message': '文件不存在'})
            
    except Exception as e:
        logger.error(f"下载文件失败: {e}")
        return jsonify({'status': 'error', 'message': '下载失败'})

# 配置相关
@app.route('/api/config', methods=['GET'])
def get_config_info():
    """获取配置信息"""
    try:
        return jsonify({
            'status': 'success',
            'config': {
                'demo_mode': DEMO_MODE,
                'demo_wait_time': DEMO_WAIT_TIME,
                'upload_folder': app.config['UPLOAD_FOLDER'],
                'result_folder': app.config['RESULT_FOLDER'],
                'max_content_length': app.config['MAX_CONTENT_LENGTH']
            }
        })
    except Exception as e:
        logger.error(f"获取配置失败: {e}")
        return jsonify({'status': 'error', 'message': '获取配置失败'})

# 文件上传功能
@app.route('/api/upload', methods=['POST'])
def upload_file():
    """文件上传（仅返回成功提示，不实际保存）"""
    try:
        if 'file' not in request.files:
            return jsonify({'status': 'error', 'message': '没有选择文件'})
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'status': 'error', 'message': '没有选择文件'})
        
        if file and allowed_file(file.filename):
            # 生成文件ID用于前端显示
            file_id = str(uuid.uuid4())
            filename = secure_filename(file.filename)
            
            # 直接返回成功，不实际保存文件
            return jsonify({
                'status': 'success',
                'data': {
                    'file_id': file_id,
                    'filename': filename
                },
                'message': '文件上传成功'
            })
        else:
            return jsonify({'status': 'error', 'message': '不支持的文件类型'})
    except Exception as e:
        logger.error(f"文件上传失败: {e}")
        return jsonify({'status': 'error', 'message': f'上传失败: {str(e)}'})

# 演示模式的核心功能
@app.route('/api/noise/start', methods=['POST'])
def start_noise_processing():
    """开始加噪处理 - 演示模式"""
    try:
        data = request.get_json()
        file_id = data.get('file_id')
        intensity = data.get('intensity', 8.0)
        
        if not file_id:
            return jsonify({'status': 'error', 'message': '文件ID不能为空'})
        
        # 生成任务ID
        task_id = str(uuid.uuid4())
        TASK_START_TIME[task_id] = time.time()
        
        # 在后台线程中模拟处理过程
        def demo_processing():
            time.sleep(DEMO_WAIT_TIME)  # 等待50秒
            
            # 复制演示结果图片到结果目录
            result_filename = f"noised_{task_id}.png"
            result_path = os.path.join(app.config['RESULT_FOLDER'], result_filename)
            
            try:
                shutil.copy2(DEMO_RESULT_IMAGE, result_path)
                logger.info(f"演示模式：任务 {task_id} 处理完成")
            except Exception as e:
                logger.error(f"演示模式：复制结果文件失败: {e}")
        
        # 启动后台线程
        thread = threading.Thread(target=demo_processing)
        thread.daemon = True
        thread.start()
        
        # 添加历史记录
        user_id = session.get('user_id')
        if user_id:
            record_data = {
                'filename': f'task_{task_id}',
                'original_filename': f'uploaded_file_{file_id}',
                'noise_intensity': intensity,
                'processing_time': DEMO_WAIT_TIME,
                'metadata': {
                    'demo_mode': True, 
                    'task_type': 'noise_processing',
                    'task_id': task_id,  # 将task_id存储在metadata中
                    'description': '图片加噪处理'
                }
            }
            history_manager.add_processing_record(user_id, record_data)
        
        return jsonify({
            'status': 'success',
            'data': {
                'task_id': task_id
            },
            'message': f'演示模式：加噪处理已启动，预计等待{DEMO_WAIT_TIME}秒',
            'demo_mode': True,
            'wait_time': DEMO_WAIT_TIME
        })
                
    except Exception as e:
        logger.error(f"开始加噪处理失败: {e}")
        return jsonify({'status': 'error', 'message': f'处理失败: {str(e)}'})

@app.route('/api/noise/result/<task_id>', methods=['GET'])
def get_noise_result(task_id):
    """获取加噪处理结果 - 演示模式"""
    try:
        # 检查结果文件是否存在
        result_filename = f"noised_{task_id}.png"
        result_path = os.path.join(app.config['RESULT_FOLDER'], result_filename)
        
        if os.path.exists(result_path):
            # 返回前端期望的数据格式
            return jsonify({
                'status': 'success',
                'data': {
                    'download_url': f'/api/get_noised_image/{task_id}',
                    'task_id': task_id
                },
                'task_id': task_id,
                'result_file': result_filename,
                'demo_mode': True,
                'message': '演示模式：加噪处理完成'
            })
        else:
            return jsonify({
                'status': 'processing',
                'task_id': task_id,
                'demo_mode': True,
                'message': '演示模式：处理中，请稍候...'
            })
            
    except Exception as e:
        logger.error(f"获取加噪结果失败: {e}")
        return jsonify({'status': 'error', 'message': f'获取结果失败: {str(e)}'})

@app.route('/api/get_noised_image/<task_id>', methods=['GET'])
def get_noised_image(task_id):
    """获取加噪图像信息（JSON），提供可直接显示的文件URL"""
    try:
        result_filename = f"noised_{task_id}.png"
        result_path = os.path.join(app.config['RESULT_FOLDER'], result_filename)
        if os.path.exists(result_path):
            return jsonify({'success': True, 'noised_image': f"/api/get_noised_image_file/{task_id}"})
        else:
            return jsonify({'success': False, 'error': '图像文件不存在'})
    except Exception as e:
        logger.error(f"获取加噪图像失败: {e}")
        return jsonify({'success': False, 'error': '获取图像失败'})

@app.route('/api/get_noised_image_file/<task_id>', methods=['GET'])
def get_noised_image_file(task_id):
    """返回加噪图像原始文件流，供<img src>直接引用"""
    try:
        result_filename = f"noised_{task_id}.png"
        result_path = os.path.join(app.config['RESULT_FOLDER'], result_filename)
        if os.path.exists(result_path):
            return send_file(result_path, mimetype='image/png')
        return jsonify({'success': False, 'error': '图像文件不存在'})
    except Exception as e:
        logger.error(f"获取加噪图像文件失败: {e}")
        return jsonify({'success': False, 'error': '获取图像失败'})

# 兼容原页面接口：文件上传并启动处理
@app.route('/api/upload_and_noise', methods=['POST'])
def upload_and_noise_compatible():
    """兼容原前端：上传图片并开始加噪处理，返回task_id"""
    try:
        if 'file' not in request.files:
            return jsonify({'success': False, 'error': '没有文件'})
        file = request.files['file']
        if file.filename == '':
            return jsonify({'success': False, 'error': '没有选择文件'})
        if not allowed_file(file.filename):
            return jsonify({'success': False, 'error': '不支持的文件类型'})

        task_id = str(uuid.uuid4())
        TASK_START_TIME[task_id] = time.time()

        # 后台线程模拟处理并生成结果
        def demo_processing():
            try:
                time.sleep(DEMO_WAIT_TIME)
                result_filename = f"noised_{task_id}.png"
                result_path = os.path.join(app.config['RESULT_FOLDER'], result_filename)
                shutil.copy2(DEMO_RESULT_IMAGE, result_path)
                logger.info(f"兼容接口：任务 {task_id} 处理完成")
            except Exception as ex:
                logger.error(f"兼容接口：复制结果文件失败: {ex}")

        thread = threading.Thread(target=demo_processing)
        thread.daemon = True
        thread.start()

        return jsonify({'success': True, 'task_id': task_id})
    except Exception as e:
        logger.error(f"上传并启动处理失败: {e}")
        return jsonify({'success': False, 'error': f'处理失败: {str(e)}'})

# 兼容原页面接口：查询任务状态
@app.route('/api/remote/status/<task_id>', methods=['GET'])
def remote_status_compatible(task_id):
    """兼容原前端：返回任务状态结构 {success, status: {status, progress, message}}"""
    try:
        result_filename = f"noised_{task_id}.png"
        result_path = os.path.join(app.config['RESULT_FOLDER'], result_filename)

        if os.path.exists(result_path):
            return jsonify({'success': True, 'status': {'status': 'completed', 'progress': 100, 'message': '处理完成'}})

        start_ts = TASK_START_TIME.get(task_id)
        if not start_ts:
            return jsonify({'success': False, 'error': '任务不存在'})

        elapsed = time.time() - start_ts
        progress = int(min(100, max(0, (elapsed / max(1, DEMO_WAIT_TIME)) * 100)))
        return jsonify({'success': True, 'status': {'status': 'running', 'progress': progress, 'message': '处理中'}})
    except Exception as e:
        logger.error(f"获取任务状态失败: {e}")
        return jsonify({'success': False, 'error': '获取状态失败'})

# 兼容原页面接口：获取定制化结果（返回两个图片URL）
@app.route('/api/get_customization_results/<task_id>', methods=['GET'])
def get_customization_results_compatible(task_id):
    try:
        # 固定为 demo_images 下的四张定制化图片
        ensure_demo_assets()
        clean_output = '/static/初版前端/最新/demo_images/IP原始定制化.png'
        adv_output = '/static/初版前端/最新/demo_images/IP加噪定制化.png'
        # 返回BLIP与IP-Adapter图集
        blip_images = [
            '/static/初版前端/最新/demo_images/BLIP原始定制化.png',
            '/static/初版前端/最新/demo_images/BLIP加噪定制化.png'
        ]
        ip_adapter_images = [
            '/static/初版前端/最新/demo_images/IP原始定制化.png',
            '/static/初版前端/最新/demo_images/IP加噪定制化.png'
        ]
        return jsonify({'success': True, 'clean_output': clean_output, 'adv_output': adv_output, 'blip_images': blip_images, 'ip_adapter_images': ip_adapter_images})
    except Exception as e:
        logger.error(f"获取定制化结果失败: {e}")
        return jsonify({'success': False, 'error': '获取定制化结果失败'})

# 兼容原页面接口：获取相似度结果
@app.route('/api/get_similarity_results/<task_id>/<model_type>', methods=['GET'])
def get_similarity_results_compatible(task_id, model_type):
    try:
        # 使用完整的相似度对比数据
        # IP-Adapter: 原始(0.4985,0.6899,0.5573) vs 加噪(0.1296,0.1231,0.1260)
        # BLIP: 原始(0.4681,0.6580,0.4477) vs 加噪(0.0747,0.1284,0.2239)
        values = {
            'ip_adapter': {
                'clean': {'arcface': 0.4985, 'facenet': 0.6899, 'vggface': 0.5573},
                'adv':   {'arcface': 0.1296, 'facenet': 0.1231, 'vggface': 0.1260}
            },
            'blip': {
                'clean': {'arcface': 0.4681, 'facenet': 0.6580, 'vggface': 0.4477},
                'adv':   {'arcface': 0.0747, 'facenet': 0.1284, 'vggface': 0.2239}
            }
        }

        # 依据最近一次定制化来源决定返回哪一组（默认IP-Adapter）
        source = CUSTOM_TASKS.get(task_id, {}).get('last_similarity_source', 'ip_adapter')
        clean_map = values.get(source, values['ip_adapter'])['clean']
        adv_map = values.get(source, values['ip_adapter'])['adv']
        model_key = model_type.lower()
        if model_key not in clean_map:
            return jsonify({'success': False, 'error': f'不支持的模型类型: {model_type}'})
        return jsonify({
            'success': True,
            'model_type': model_type,
            'clean_output_similarity': clean_map[model_key],
            'adv_output_similarity': adv_map[model_key]
        })
    except Exception as e:
        logger.error(f"获取相似度结果失败: {e}")
        return jsonify({'success': False, 'error': '获取相似度结果失败'})

# 兼容原页面：启动BLIP定制化（阻塞约60秒，前端显示加载中动画）
@app.route('/api/models/blip', methods=['POST'])
def start_blip_customization():
    try:
        # 可选参数
        task_id = request.form.get('task_id') or (request.json.get('task_id') if request.is_json else None)
        if task_id:
            CUSTOM_TASKS.setdefault(task_id, {})['blip'] = time.time()
            CUSTOM_TASKS[task_id]['last_similarity_source'] = 'blip'

        # 模拟处理时长（约32秒）
        total_seconds = 32
        sleep_slice = 3
        elapsed = 0
        while elapsed < total_seconds:
            time.sleep(sleep_slice)
            elapsed += sleep_slice

        # 返回BLIP结果（提供caption，并固定演示图片在 demo_images）
        return jsonify({
            'status': 'success',
            'data': {
                'caption': '这是一段由BLIP生成的演示图像描述',
                'images': [
                    '/static/初版前端/最新/demo_images/BLIP原始定制化.png',
                    '/static/初版前端/最新/demo_images/BLIP加噪定制化.png'
                ]
            }
        })
    except Exception as e:
        logger.error(f'启动BLIP定制化失败: {e}')
        return jsonify({'status': 'error', 'message': '启动失败'})

# 兼容原页面：启动IP-Adapter定制化（阻塞约70秒，前端显示加载中动画）
@app.route('/api/models/ip-adapter', methods=['POST'])
def start_ip_adapter_customization():
    try:
        task_id = request.form.get('task_id') or (request.json.get('task_id') if request.is_json else None)
        # 允许缺省task_id以兼容前端未设置的情况
        if not task_id:
            task_id = str(uuid.uuid4())
        CUSTOM_TASKS.setdefault(task_id, {})['ip_adapter'] = time.time()
        CUSTOM_TASKS[task_id]['last_similarity_source'] = 'ip_adapter'

        # 模拟处理时长（约35秒）
        total_seconds = 35
        sleep_slice = 3
        elapsed = 0
        while elapsed < total_seconds:
            time.sleep(sleep_slice)
            elapsed += sleep_slice

        # 返回两张定制化结果图（与前端updateModelResults期望字段一致），固定为 demo_images
        return jsonify({
            'status': 'success',
            'data': {
                'status': 'success',
                'clean_output_path': '/static/初版前端/最新/demo_images/IP原始定制化.png',
                'adv_output_path': '/static/初版前端/最新/demo_images/IP加噪定制化.png'
            }
        })
    except Exception as e:
        logger.error(f'启动IP-Adapter定制化失败: {e}')
        return jsonify({'status': 'error', 'message': '启动失败'})

# 结果导出为固定文件名 noise_results.png
@app.route('/api/export/noise/<task_id>', methods=['GET'])
def export_noise_result(task_id):
    try:
        result_filename = f"noised_{task_id}.png"
        result_path = os.path.join(app.config['RESULT_FOLDER'], result_filename)
        if os.path.exists(result_path):
            # 以固定文件名下载
            return send_file(result_path, as_attachment=True, download_name='noise_results.png')
        return jsonify({'success': False, 'error': '文件不存在'})
    except Exception as e:
        logger.error(f"导出加噪结果失败: {e}")
        return jsonify({'success': False, 'error': '导出失败'})

# 相似度计算 - 演示模式
@app.route('/api/similarity/<task_id>/<model_type>', methods=['GET'])
def get_similarity_data(task_id, model_type):
    """获取相似度数据 - 演示模式"""
    try:
        # 演示模式返回固定的相似度数据
        demo_similarity_data = {
            'task_id': task_id,
            'model_type': model_type,
            'similarity_score': 0.85,  # 固定的相似度分数
            'confidence': 0.92,
            'demo_mode': True,
            'timestamp': datetime.now().isoformat()
        }
        
        return jsonify({
            'status': 'success',
            'data': demo_similarity_data
        })
        
    except Exception as e:
        logger.error(f"获取相似度数据失败: {e}")
        return jsonify({'status': 'error', 'message': f'获取相似度数据失败: {str(e)}'})

# 错误处理
@app.errorhandler(404)
def not_found(error):
    return jsonify({'status': 'error', 'message': '页面未找到'}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({'status': 'error', 'message': '服务器内部错误'}), 500

if __name__ == '__main__':
    app.run(
        host='0.0.0.0',
        port=5000,
        debug=True
    )
