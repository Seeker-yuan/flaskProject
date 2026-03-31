/**
 * 主题管理器 - ID防火墙增强版
 * 支持多主题切换、本地存储、系统主题检测
 */

class ThemeManager {
    constructor() {
        this.themes = {
            light: {
                name: '浅色主题',
                icon: 'fas fa-sun',
                description: '清新明亮的白天模式'
            },
            dark: {
                name: '深色主题', 
                icon: 'fas fa-moon',
                description: '护眼舒适的夜间模式'
            },
            cyberpunk: {
                name: '赛博朋克',
                icon: 'fas fa-robot',
                description: '酷炫的未来科技风格'
            },
            professional: {
                name: '商务专业',
                icon: 'fas fa-briefcase',
                description: '简洁的商务办公风格'
            }
        };
        
        this.currentTheme = this.getStoredTheme() || this.getSystemTheme();
        this.selectorVisible = false;
        
        this.init();
    }
    
    init() {
        this.createThemeToggleButton();
        this.createThemeSelector();
        this.applyTheme(this.currentTheme);
        this.bindEvents();
        this.detectSystemThemeChange();
    }
    
    createThemeToggleButton() {
        const button = document.createElement('button');
        button.className = 'theme-toggle-btn';
        button.innerHTML = '<i class="fas fa-palette"></i>';
        button.title = '切换主题';
        button.onclick = () => this.toggleSelector();
        
        document.body.appendChild(button);
        this.toggleButton = button;
    }
    
    createThemeSelector() {
        const selector = document.createElement('div');
        selector.className = 'theme-selector';
        selector.style.display = 'none';
        
        selector.innerHTML = `
            <h4><i class="fas fa-palette"></i> 选择主题</h4>
            <div class="theme-options">
                ${Object.entries(this.themes).map(([key, theme]) => `
                    <div class="theme-option ${key === this.currentTheme ? 'active' : ''}" 
                         data-theme="${key}">
                        <div class="theme-preview ${key}">
                            <i class="${theme.icon}" style="font-size: 0.8rem;"></i>
                        </div>
                        <div class="theme-info">
                            <div class="theme-name">${theme.name}</div>
                        </div>
                        ${key === this.currentTheme ? '<i class="fas fa-check"></i>' : ''}
                    </div>
                `).join('')}
            </div>
            <div style="margin-top: 15px; padding-top: 15px; border-top: 1px solid var(--border);">
                <label style="display: flex; align-items: center; gap: 8px; font-size: 0.9rem; color: var(--text-secondary);">
                    <input type="checkbox" id="auto-theme-toggle" ${this.getAutoTheme() ? 'checked' : ''}>
                    跟随系统主题
                </label>
            </div>
        `;
        
        document.body.appendChild(selector);
        this.selector = selector;
    }
    
    bindEvents() {
        // 主题选项点击事件
        this.selector.addEventListener('click', (e) => {
            const option = e.target.closest('.theme-option');
            if (option) {
                const theme = option.dataset.theme;
                this.setTheme(theme);
                this.hideSelector();
            }
        });
        
        // 自动主题切换
        const autoToggle = this.selector.querySelector('#auto-theme-toggle');
        autoToggle.addEventListener('change', (e) => {
            this.setAutoTheme(e.target.checked);
            if (e.target.checked) {
                this.setTheme(this.getSystemTheme());
            }
        });
        
        // 点击外部关闭选择器
        document.addEventListener('click', (e) => {
            if (!this.selector.contains(e.target) && 
                !this.toggleButton.contains(e.target)) {
                this.hideSelector();
            }
        });
        
        // ESC键关闭
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape' && this.selectorVisible) {
                this.hideSelector();
            }
        });
    }
    
    toggleSelector() {
        if (this.selectorVisible) {
            this.hideSelector();
        } else {
            this.showSelector();
        }
    }
    
    showSelector() {
        this.selector.style.display = 'block';
        this.selector.style.animation = 'fadeIn 0.3s ease';
        this.selectorVisible = true;
        
        // 更新当前主题标记
        this.updateActiveTheme();
    }
    
    hideSelector() {
        this.selector.style.animation = 'fadeOut 0.3s ease';
        setTimeout(() => {
            this.selector.style.display = 'none';
        }, 300);
        this.selectorVisible = false;
    }
    
    updateActiveTheme() {
        this.selector.querySelectorAll('.theme-option').forEach(option => {
            const isActive = option.dataset.theme === this.currentTheme;
            option.classList.toggle('active', isActive);
            
            const checkIcon = option.querySelector('.fas.fa-check');
            if (checkIcon) checkIcon.remove();
            
            if (isActive) {
                option.insertAdjacentHTML('beforeend', '<i class="fas fa-check"></i>');
            }
        });
    }
    
    setTheme(theme) {
        if (!this.themes[theme]) return;
        
        this.currentTheme = theme;
        this.applyTheme(theme);
        this.storeTheme(theme);
        this.updateActiveTheme();
        this.updateToggleButton(theme);
        
        // 触发主题变更事件
        document.dispatchEvent(new CustomEvent('themeChanged', {
            detail: { theme, themeName: this.themes[theme].name }
        }));
        
        // 显示切换提示
        this.showThemeNotification(this.themes[theme].name);
    }
    
    applyTheme(theme) {
        document.documentElement.setAttribute('data-theme', theme);
        
        // 更新页面标题颜色（移动端）
        this.updateMetaThemeColor(theme);
    }
    
    updateToggleButton(theme) {
        const themeIcon = this.themes[theme].icon;
        this.toggleButton.innerHTML = `<i class="${themeIcon}"></i>`;
    }
    
    updateMetaThemeColor(theme) {
        let metaThemeColor = document.querySelector('meta[name=theme-color]');
        if (!metaThemeColor) {
            metaThemeColor = document.createElement('meta');
            metaThemeColor.name = 'theme-color';
            document.head.appendChild(metaThemeColor);
        }
        
        const colors = {
            light: '#4361ee',
            dark: '#bb86fc',
            cyberpunk: '#00ff88',
            professional: '#2c5aa0'
        };
        
        metaThemeColor.content = colors[theme] || colors.light;
    }
    
    showThemeNotification(themeName) {
        // 创建通知提示
        const notification = document.createElement('div');
        notification.style.cssText = `
            position: fixed;
            top: 120px;
            right: 20px;
            background: var(--success);
            color: white;
            padding: 12px 20px;
            border-radius: 8px;
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
            z-index: 10000;
            animation: slideInRight 0.3s ease;
            font-size: 0.9rem;
            display: flex;
            align-items: center;
            gap: 8px;
        `;
        
        notification.innerHTML = `
            <i class="fas fa-check-circle"></i>
            已切换到${themeName}
        `;
        
        document.body.appendChild(notification);
        
        setTimeout(() => {
            notification.style.animation = 'slideOutRight 0.3s ease';
            setTimeout(() => {
                if (notification.parentNode) {
                    notification.parentNode.removeChild(notification);
                }
            }, 300);
        }, 2000);
    }
    
    getSystemTheme() {
        if (window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches) {
            return 'dark';
        }
        return 'light';
    }
    
    detectSystemThemeChange() {
        if (window.matchMedia) {
            const mediaQuery = window.matchMedia('(prefers-color-scheme: dark)');
            mediaQuery.addEventListener('change', (e) => {
                if (this.getAutoTheme()) {
                    this.setTheme(e.matches ? 'dark' : 'light');
                }
            });
        }
    }
    
    storeTheme(theme) {
        localStorage.setItem('id-firewall-theme', theme);
    }
    
    getStoredTheme() {
        return localStorage.getItem('id-firewall-theme');
    }
    
    setAutoTheme(enabled) {
        localStorage.setItem('id-firewall-auto-theme', enabled.toString());
    }
    
    getAutoTheme() {
        return localStorage.getItem('id-firewall-auto-theme') === 'true';
    }
}

// 添加必要的CSS动画
const style = document.createElement('style');
style.textContent = `
    @keyframes fadeIn {
        from { opacity: 0; transform: translateY(-10px); }
        to { opacity: 1; transform: translateY(0); }
    }
    
    @keyframes fadeOut {
        from { opacity: 1; transform: translateY(0); }
        to { opacity: 0; transform: translateY(-10px); }
    }
    
    @keyframes slideInRight {
        from { opacity: 0; transform: translateX(100%); }
        to { opacity: 1; transform: translateX(0); }
    }
    
    @keyframes slideOutRight {
        from { opacity: 1; transform: translateX(0); }
        to { opacity: 0; transform: translateX(100%); }
    }
`;
document.head.appendChild(style);

// 页面加载完成后初始化主题管理器
document.addEventListener('DOMContentLoaded', () => {
    window.themeManager = new ThemeManager();
    
    // 监听主题变更事件
    document.addEventListener('themeChanged', (e) => {
        console.log(`主题已切换到: ${e.detail.themeName}`);
        
        // 可以在这里添加主题变更后的其他处理逻辑
        // 例如：更新图表颜色、刷新组件等
    });
});

// 导出主题管理器类
if (typeof module !== 'undefined' && module.exports) {
    module.exports = ThemeManager;
}