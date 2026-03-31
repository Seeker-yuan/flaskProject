// 全局变量
let imageData = [];
let currentModelType = 'arcface';
let currentTaskId = null;
let currentUser = null; // 当前登录用户信息

// 页面加载时初始化
document.addEventListener('DOMContentLoaded', function() {
    console.log('页面加载完成，开始初始化...');
    checkAuthStatus(); // 检查登录状态
    setupTabs();
    setupUploadArea();
});

// 检查登录状态
async function checkAuthStatus() {
    try {
        const response = await fetch('/api/auth/check');
        const result = await response.json();
        
        if (result.status === 'success') {
            if (result.authenticated) {
                currentUser = {
                    user_id: result.user_id,
                    username: result.username
                };
                console.log('用户已登录:', currentUser);
                // 可以在这里更新UI显示用户信息
            } else {
                console.log('用户未登录');
                currentUser = null;
                // 可以考虑重定向到登录页面或显示登录提示
                // window.location.href = '/';
            }
        }
    } catch (error) {
        console.error('检查登录状态失败:', error);
        currentUser = null;
    }
}

// 设置标签页切换
function setupTabs() {
    const tabBtns = document.querySelectorAll('.tab-btn');
    const sections = document.querySelectorAll('.section-content');
    
    tabBtns.forEach(btn => {
        btn.addEventListener('click', function() {
            const tabId = this.getAttribute('data-tab');
            
            // 激活选中的标签
            tabBtns.forEach(btn => btn.classList.remove('active'));
            this.classList.add('active');
            
            // 显示对应的内容区域
            sections.forEach(section => {
                if (section.id === tabId + '-section') {
                    section.style.display = 'block';
                } else {
                    section.style.display = 'none';
                }
            });
            
            // 如果是测试标签页，更新测试图库
            if (tabId === 'test') {
                updateTestGallery();
            } else if (tabId === 'history') {
                loadHistory();
            }
        });
    });
}

// 设置上传区域
function setupUploadArea() {
    console.log('设置上传区域...');
    const uploadArea = document.getElementById('upload-area');
    const fileInput = document.getElementById('file-input');
    const imagePreview = document.getElementById('image-preview');
    const originalImg = document.getElementById('original-img');
    const originalPlaceholder = document.getElementById('original-placeholder');
    const noisedImg = document.getElementById('noised-img');
    const noisedPlaceholder = document.getElementById('noised-placeholder');
    
    if (!uploadArea || !fileInput) {
        console.error('上传区域或文件输入元素未找到');
        return;
    }
    
    // 设置点击上传区域选择文件
    uploadArea.addEventListener('click', () => {
        console.log('点击上传区域');
        fileInput.click();
    });
    
    // 文件选择处理
    fileInput.addEventListener('change', function(e) {
        console.log('文件选择变化...');
        if (this.files && this.files[0]) {
            handleFileSelect(this.files[0]);
        }
    });
    
    // 设置拖放功能
    uploadArea.addEventListener('dragover', function(e) {
        e.preventDefault();
        e.stopPropagation();
        this.classList.add('dragover');
    });
    
    uploadArea.addEventListener('dragleave', function(e) {
        e.preventDefault();
        e.stopPropagation();
        this.classList.remove('dragover');
    });
    
    uploadArea.addEventListener('drop', function(e) {
        e.preventDefault();
        e.stopPropagation();
        this.classList.remove('dragover');
        
        if (e.dataTransfer.files && e.dataTransfer.files[0]) {
            handleFileSelect(e.dataTransfer.files[0]);
        }
    });
    
    // 设置强度滑块
    const intensitySlider = document.getElementById('noise-intensity');
    const intensityValue = document.getElementById('intensity-value');
    
    if (intensitySlider && intensityValue) {
        intensitySlider.addEventListener('input', function() {
            intensityValue.textContent = this.value;
        });
    }
    
    // 设置按钮事件
    const processBtn = document.getElementById('process-btn');
    const newImageBtn = document.getElementById('new-image-btn');
    
    if (processBtn) {
        processBtn.addEventListener('click', startNoiseProcessing);
    }
    
    if (newImageBtn) {
        newImageBtn.addEventListener('click', () => {
            resetImagePreview();
            uploadArea.style.display = 'block';
        });
    }
    
    // 退出按钮事件
    const logoutBtn = document.getElementById('logout-btn');
    if (logoutBtn) {
        logoutBtn.addEventListener('click', logout);
    }
}

// 处理文件选择
function handleFileSelect(file) {
    console.log('处理文件选择:', file.name);
    const uploadArea = document.getElementById('upload-area');
    const imagePreview = document.getElementById('image-preview');
    const originalImg = document.getElementById('original-img');
    const originalPlaceholder = document.getElementById('original-placeholder');
    
    if (!file.type.match('image.*')) {
        alert('请选择图片文件');
        return;
    }
    
    // 显示预览
    const reader = new FileReader();
    reader.onload = function(e) {
        originalImg.src = e.target.result;
        originalImg.style.display = 'block';
        originalPlaceholder.style.display = 'none';
        imagePreview.style.display = 'block';
        uploadArea.style.display = 'none';
    };
    reader.readAsDataURL(file);
    
    // 文件已在本地处理，无需上传到服务器
    console.log('文件已在本地加载完成');
}

// 开始加噪处理
async function startNoiseProcessing() {
    const processBtn = document.getElementById('process-btn');
    const intensityValue = document.getElementById('intensity-value').textContent;
    const processingOverlay = document.getElementById('processing-overlay');
    const progressBar = document.getElementById('progress-bar');
    const progressText = document.getElementById('progress-text');
    const successOverlay = document.getElementById('success-overlay');
    
    try {
        // 禁用处理按钮
        processBtn.disabled = true;
        processBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> 处理中...';
        
        // 显示进度条
        processingOverlay.style.display = 'flex';
        
        // 生成任务ID
        const taskId = 'task_' + Date.now();
        currentTaskId = taskId;
        
        // 200步进度条，50秒内完成，随机速度
        const totalSteps = 200;
        const totalTime = 50000; // 50秒
        let currentStep = 0;
        
        // 创建随机时间间隔数组
        const intervals = [];
        for (let i = 0; i < totalSteps; i++) {
            intervals.push(Math.random() * 100 + 50); // 50-150ms随机间隔
        }
        
        // 调整间隔以确保总时间接近50秒
        const totalIntervalTime = intervals.reduce((sum, interval) => sum + interval, 0);
        const scaleFactor = totalTime / totalIntervalTime;
        intervals.forEach((interval, index) => {
            intervals[index] = interval * scaleFactor;
        });
        
        // 执行进度更新
        for (let i = 0; i < totalSteps; i++) {
            await new Promise(resolve => setTimeout(resolve, intervals[i]));
            currentStep = i + 1;
            const progress = Math.round((currentStep / totalSteps) * 100);
            progressBar.style.width = progress + '%';
            progressText.textContent = `${progress}% (${currentStep}/${totalSteps})`;
        }
        
        // 隐藏进度条，显示成功提示
        processingOverlay.style.display = 'none';
        successOverlay.style.display = 'flex';
        
        // 显示加噪后的图片（使用demo_images/noised_results.png）
        const originalImg = document.getElementById('original-img');
        const noisedImg = document.getElementById('noised-img');
        const noisedPlaceholder = document.getElementById('noised-placeholder');
        
        // 使用固定的noised_results.png作为结果
        noisedImg.src = '/static/初版前端/最新/demo_images/noised_results.png';
        noisedImg.style.display = 'block';
        noisedPlaceholder.style.display = 'none';
        
        // 添加到图库数据
        const newImageData = {
            id: taskId,
            originalSrc: originalImg.src,
            noisedSrc: noisedImg.src,
            filename: '加噪图片 ' + taskId.substring(5, 13),
            intensity: intensityValue,
            timestamp: new Date().toLocaleString()
        };
        
        imageData.unshift(newImageData);
        
        // 如果用户已登录，添加到历史记录
        if (currentUser && currentUser.user_id) {
            await addToHistory(taskId, 'noise', `图片加噪处理 - 强度: ${intensityValue}`);
        }
        
        // 3秒后隐藏成功提示
        setTimeout(() => {
            successOverlay.style.display = 'none';
        }, 3000);
        
    } catch (error) {
        console.error('处理过程中发生错误:', error);
        alert('处理失败: ' + error.message);
        processingOverlay.style.display = 'none';
    } finally {
        // 恢复按钮状态
        processBtn.disabled = false;
        processBtn.innerHTML = '<i class="fas fa-bolt"></i> 开始加噪';
    }
}

// 添加历史记录
async function addToHistory(taskId, taskType, description) {
    try {
        const response = await fetch('/api/history', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                task_id: taskId,
                task_type: taskType,
                description: description
            })
        });
        
        const result = await response.json();
        
        if (result.status === 'success') {
            console.log('历史记录添加成功');
        } else {
            console.error('添加历史记录失败:', result.message);
        }
    } catch (error) {
        console.error('添加历史记录时发生错误:', error);
    }
}

// 重置图片预览区域
function resetImagePreview() {
    const imagePreview = document.getElementById('image-preview');
    const originalImg = document.getElementById('original-img');
    const originalPlaceholder = document.getElementById('original-placeholder');
    const noisedImg = document.getElementById('noised-img');
    const noisedPlaceholder = document.getElementById('noised-placeholder');
    const processingOverlay = document.getElementById('processing-overlay');
    const successOverlay = document.getElementById('success-overlay');
    
    imagePreview.style.display = 'none';
    originalImg.src = '';
    originalImg.style.display = 'none';
    originalPlaceholder.style.display = 'flex';
    noisedImg.src = '';
    noisedImg.style.display = 'none';
    noisedPlaceholder.style.display = 'flex';
    processingOverlay.style.display = 'none';
    successOverlay.style.display = 'none';
}

// 更新测试图库显示
function updateTestGallery() {
    const testThumbnails = document.getElementById('test-thumbnails');
    if (!testThumbnails) return;
    
    if (imageData.length === 0) {
        // 显示空状态
        testThumbnails.innerHTML = `
            <div class="empty-state" style="text-align: center; padding: 60px 20px; color: var(--text-secondary);">
                <i class="fas fa-images" style="font-size: 3rem; margin-bottom: 20px; opacity: 0.3;"></i>
                <h4 style="margin-bottom: 10px;">暂无图片</h4>
                <p>请先到"图片加噪处理"页面上传并处理图片</p>
                <button class="btn" onclick="document.querySelector('[data-tab=noise]').click()" style="margin-top: 15px;">
                    <i class="fas fa-magic"></i> 前往加噪处理
                </button>
            </div>
        `;
    } else {
        // 显示图片缩略图
        let thumbnailsHTML = '';
        imageData.forEach(item => {
            thumbnailsHTML += `
                <div class="thumbnail" data-id="${item.id}" onclick="showTestDetail('${item.id}')">
                    <img src="${item.noisedSrc}" alt="加噪图片 ${item.id}">
                    <div class="thumbnail-info">
                        <div class="thumbnail-title">${item.filename}</div>
                        <div class="thumbnail-meta">
                            <span><i class="fas fa-bolt"></i> 强度: ${item.intensity}/255</span>
                            <span><i class="fas fa-clock"></i> ${item.timestamp}</span>
                        </div>
                    </div>
                </div>
            `;
        });
        testThumbnails.innerHTML = thumbnailsHTML;
    }
}

// 显示测试详情
function showTestDetail(imageId) {
    const imageItem = imageData.find(item => item.id === imageId);
    if (!imageItem) return;
    
    // 隐藏图库视图，显示详情视图
    document.getElementById('gallery-view').style.display = 'none';
    document.getElementById('test-detail').style.display = 'block';
    
    // 更新详情页面的图片
    document.getElementById('test-original-img').src = imageItem.originalSrc;
    document.getElementById('test-noised-img').src = imageItem.noisedSrc;
    document.getElementById('test-noised-img').setAttribute('data-id', imageItem.id);
    
    // 重置测试结果
    document.getElementById('test-results').style.display = 'none';
    document.getElementById('similarity-score').textContent = '-- %';
    document.getElementById('model-used').textContent = '--';
    document.getElementById('confidence-level').textContent = '-- %';
    
    // 设置当前模型类型
    const modelBtns = document.querySelectorAll('.model-btn');
    modelBtns.forEach(btn => {
        btn.classList.remove('active');
        if (btn.getAttribute('data-model') === 'arcface') {
            btn.classList.add('active');
        }
    });
    currentModelType = 'arcface';
    
    // 设置测试按钮事件
    const runTestBtn = document.getElementById('run-test-btn');
    if (runTestBtn) {
        runTestBtn.onclick = function() {
            runSimilarityTest(imageId, currentModelType);
        };
    }
    
    // 设置模型选择按钮事件
    modelBtns.forEach(btn => {
        btn.onclick = function() {
            modelBtns.forEach(b => b.classList.remove('active'));
            this.classList.add('active');
            currentModelType = this.getAttribute('data-model');
        };
    });
}

// 返回图库视图
function backToGallery() {
    document.getElementById('gallery-view').style.display = 'block';
    document.getElementById('test-detail').style.display = 'none';
}

// 运行相似度测试
async function runSimilarityTest(imageId, modelType) {
    const runTestBtn = document.getElementById('run-test-btn');
    const testResults = document.getElementById('test-results');
    const similarityScore = document.getElementById('similarity-score');
    const modelUsed = document.getElementById('model-used');
    const confidenceLevel = document.getElementById('confidence-level');
    
    try {
        // 禁用测试按钮
        runTestBtn.disabled = true;
        runTestBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> 测试中...';
        
        // 请求相似度测试
        const response = await fetch(`/api/similarity/${imageId}/${modelType}`);
        const result = await response.json();
        
        if (result.status === 'success') {
            const data = result.data;
            
            // 显示测试结果
            similarityScore.textContent = Math.round(data.similarity_score * 100) + ' %';
            modelUsed.textContent = modelType.toUpperCase();
            confidenceLevel.textContent = Math.round(data.confidence * 100) + ' %';
            testResults.style.display = 'block';
            
            // 如果用户已登录，添加到历史记录
            if (currentUser && currentUser.user_id) {
                await addToHistory(imageId, 'similarity', `相似度测试 - 模型: ${modelType.toUpperCase()} - 得分: ${Math.round(data.similarity_score * 100)}%`);
            }
        } else {
            alert('测试失败: ' + result.message);
        }
    } catch (error) {
        console.error('测试过程中发生错误:', error);
        alert('测试失败: ' + error.message);
    } finally {
        // 恢复按钮状态
        runTestBtn.disabled = false;
        runTestBtn.innerHTML = '<i class="fas fa-play-circle"></i> 运行测试';
    }
}

// 加载历史记录
async function loadHistory() {
    const historyList = document.getElementById('history-list');
    if (!historyList) return;
    
    try {
        // 显示加载中
        historyList.innerHTML = `
            <div class="loading" style="text-align: center; padding: 40px;">
                <i class="fas fa-spinner fa-spin" style="font-size: 2rem; margin-bottom: 15px;"></i>
                <p>加载历史记录中...</p>
            </div>
        `;
        
        // 请求历史记录
        const response = await fetch('/api/history');
        const result = await response.json();
        
        if (result.status === 'success') {
            const historyData = result.data;
            
            if (historyData.length === 0) {
                historyList.innerHTML = `
                    <div class="empty-state" style="text-align: center; padding: 60px 20px; color: var(--text-secondary);">
                        <i class="fas fa-history" style="font-size: 3rem; margin-bottom: 20px; opacity: 0.3;"></i>
                        <h4 style="margin-bottom: 10px;">暂无历史记录</h4>
                        <p>您的操作历史将显示在这里</p>
                    </div>
                `;
            } else {
                let historyHTML = '';
                
                historyData.forEach(item => {
                    historyHTML += `
                        <div class="history-item">
                            <div class="history-icon">
                                <i class="${item.type === 'noise' ? 'fas fa-magic' : 'fas fa-flask'}"></i>
                            </div>
                            <div class="history-content">
                                <div class="history-title">${item.title}</div>
                                <div class="history-meta">
                                    <span><i class="fas fa-calendar"></i> ${new Date(item.timestamp).toLocaleString()}</span>
                                    <span><i class="fas fa-tag"></i> ${item.type === 'noise' ? '加噪处理' : '攻击测试'}</span>
                                </div>
                                <div class="history-details">${item.details || '无详细信息'}</div>
                            </div>
                            <div class="history-actions">
                                <button class="btn-icon" onclick="deleteHistory('${item.id}')">
                                    <i class="fas fa-trash-alt"></i>
                                </button>
                            </div>
                        </div>
                    `;
                });
                
                historyList.innerHTML = historyHTML;
            }
        } else {
            historyList.innerHTML = `
                <div class="error-state" style="text-align: center; padding: 40px; color: var(--danger);">
                    <i class="fas fa-exclamation-circle" style="font-size: 2rem; margin-bottom: 15px;"></i>
                    <p>加载历史记录失败: ${result.message}</p>
                </div>
            `;
        }
    } catch (error) {
        console.error('加载历史记录失败:', error);
        historyList.innerHTML = `
            <div class="error-state" style="text-align: center; padding: 40px; color: var(--danger);">
                <i class="fas fa-exclamation-circle" style="font-size: 2rem; margin-bottom: 15px;"></i>
                <p>加载历史记录失败: ${error.message}</p>
            </div>
        `;
    }
}

// 删除历史记录
async function deleteHistory(historyId) {
    if (!confirm('确定要删除此历史记录吗？')) return;
    
    try {
        const response = await fetch(`/api/history/${historyId}`, {
            method: 'DELETE'
        });
        
        const result = await response.json();
        
        if (result.status === 'success') {
            loadHistory(); // 重新加载历史记录
        } else {
            alert('删除失败: ' + result.message);
        }
    } catch (error) {
        console.error('删除历史记录失败:', error);
        alert('删除失败: ' + error.message);
    }
}

// 登出功能
async function logout() {
    if (confirm('确定要退出登录吗？')) {
        try {
            const response = await fetch('/api/auth/logout');
            const result = await response.json();
            
            if (result.status === 'success') {
                window.location.href = '/';
            } else {
                alert('退出失败: ' + result.message);
            }
        } catch (error) {
            console.error('退出失败:', error);
            alert('退出失败: ' + error.message);
        }
    }
}
