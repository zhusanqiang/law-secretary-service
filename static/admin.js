// admin.js - 管理界面JavaScript
let currentTenant = null;
let authToken = null;
let usageChart = null;
let statusChart = null;

// 页面加载时初始化
document.addEventListener('DOMContentLoaded', function() {
    // 检查是否已登录（从localStorage获取token）
    authToken = localStorage.getItem('mcp_auth_token');
    if (!authToken) {
        // 如果没有token，重定向到登录页或显示登录模态框
        showLoginModal();
    } else {
        // 加载租户信息
        loadTenantInfo();
        // 加载仪表板数据
        loadDashboard();
    }
});

// 显示登录模态框
function showLoginModal() {
    // 创建登录模态框（简化版，实际应该有更好的UI）
    const email = prompt('请输入邮箱：');
    const apiKey = prompt('请输入API Key：');
    const apiSecret = prompt('请输入API Secret：');

    if (email && apiKey && apiSecret) {
        login(email, apiKey, apiSecret);
    }
}

// 登录函数
async function login(email, apiKey, apiSecret) {
    try {
        const response = await fetch('/api/v1/auth/login', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                email: email,
                api_key: apiKey,
                api_secret: apiSecret
            })
        });

        if (response.ok) {
            const data = await response.json();
            authToken = data.token;
            localStorage.setItem('mcp_auth_token', authToken);
            location.reload();
        } else {
            alert('登录失败：' + (await response.text()));
        }
    } catch (error) {
        alert('登录错误：' + error.message);
    }
}

// 显示不同的内容区域
function showSection(sectionId) {
    // 隐藏所有内容区域
    document.querySelectorAll('.content-section').forEach(section => {
        section.style.display = 'none';
    });

    // 显示选中的区域
    document.getElementById(sectionId).style.display = 'block';

    // 更新导航高亮
    document.querySelectorAll('.nav-link').forEach(link => {
        link.classList.remove('active');
    });
    
    // 查找并激活对应的导航链接
    const targetLink = Array.from(document.querySelectorAll('.nav-link')).find(link => {
        return link.getAttribute('onclick') && link.getAttribute('onclick').includes(sectionId);
    });
    
    if (targetLink) {
        targetLink.classList.add('active');
    }

    // 根据区域加载相应数据
    switch(sectionId) {
        case 'dashboard':
            loadDashboard();
            break;
        case 'templates':
            loadTemplates();
            break;
        case 'usage':
            loadUsage(30);
            break;
        case 'api':
            loadApiKeys();
            break;
    }
}

// 加载租户信息
async function loadTenantInfo() {
    try {
        const response = await fetch('/api/v1/tenants/me', {
            headers: {
                'Authorization': `Bearer ${authToken}`
            }
        });

        if (response.ok) {
            const data = await response.json();
            currentTenant = data.tenant;

            // 更新UI
            document.getElementById('tenantName').value = currentTenant.name;
            document.getElementById('tenantEmail').value = currentTenant.email;
            document.getElementById('billingPlan').value = currentTenant.billing_plan;

            // 更新使用限制
            updateUsageLimit(data.usage);
        }
    } catch (error) {
        console.error('加载租户信息失败:', error);
    }
}

// 更新使用限制显示
function updateUsageLimit(usage) {
    const percent = Math.round(usage.percentage_used);
    document.getElementById('usagePercent').textContent = `${percent}%`;
    document.getElementById('usageProgressBar').style.width = `${percent}%`;
    document.getElementById('usageDetails').textContent =
        `已使用 ${usage.current_usage} / ${usage.max_requests_per_day}`;

    // 根据使用率改变颜色
    const progressBar = document.getElementById('usageProgressBar');
    if (percent > 90) {
        progressBar.className = 'progress-bar bg-danger';
    } else if (percent > 70) {
        progressBar.className = 'progress-bar bg-warning';
    } else {
        progressBar.className = 'progress-bar bg-success';
    }
}

// 加载仪表板数据
async function loadDashboard() {
    try {
        const response = await fetch('/api/v1/usage?days=1', {
            headers: {
                'Authorization': `Bearer ${authToken}`
            }
        });

        if (response.ok) {
            const data = await response.json();

            // 更新统计卡片
            document.getElementById('todayUsage').textContent = data.summary.total_requests;
            document.getElementById('successRate').textContent = data.summary.success_rate;
            document.getElementById('avgResponseTime').textContent =
                `${Math.round(data.summary.avg_processing_time_ms)}ms`;
        }

        // 加载模板数量
        const templateResponse = await fetch('/api/v1/templates?limit=1', {
            headers: {
                'Authorization': `Bearer ${authToken}`
            }
        });

        if (templateResponse.ok) {
            // 实际应该从响应头或其他方式获取总数
            document.getElementById('templateCount').textContent = '0'; // 临时值
        }
    } catch (error) {
        console.error('加载仪表板数据失败:', error);
    }
}

// 加载模板列表
async function loadTemplates() {
    try {
        const search = document.getElementById('templateSearch').value;
        const category = document.getElementById('templateCategory').value;
        const showPublic = document.getElementById('showPublic').checked;

        let url = `/api/v1/templates?search=${search}`;
        if (category) url += `&category=${category}`;
        if (showPublic) url += `&is_public=true`;

        const response = await fetch(url, {
            headers: {
                'Authorization': `Bearer ${authToken}`
            }
        });

        if (response.ok) {
            const templates = await response.json();
            displayTemplates(templates);
        }
    } catch (error) {
        console.error('加载模板失败:', error);
    }
}

// 显示模板列表
function displayTemplates(templates) {
    const container = document.getElementById('templateList');
    container.innerHTML = '';

    templates.forEach(template => {
        const card = document.createElement('div');
        card.className = 'col-md-4 mb-3';
        card.innerHTML = `
            <div class="card template-card h-100">
                <div class="card-body">
                    <h5 class="card-title">
                        ${template.name}
                        ${template.is_public ? '<span class="badge bg-info ms-2">公开</span>' : ''}
                    </h5>
                    <p class="card-text text-muted">${template.description || '无描述'}</p>
                    <div class="d-flex justify-content-between align-items-center">
                        <small class="text-muted">${template.category}</small>
                        <div>
                            <button class="btn btn-sm btn-outline-primary" onclick="editTemplate('${template.template_id}')">
                                <i class="bi bi-pencil"></i>
                            </button>
                            <button class="btn btn-sm btn-outline-danger" onclick="deleteTemplate('${template.template_id}')">
                                <i class="bi bi-trash"></i>
                            </button>
                        </div>
                    </div>
                </div>
            </div>
        `;
        container.appendChild(card);
    });
}

// 保存模板
async function saveTemplate() {
    const templateData = {
        name: document.getElementById('templateName').value,
        category: document.getElementById('templateCategory').value,
        description: document.getElementById('templateDescription').value,
        content: document.getElementById('templateContent').value,
        is_public: document.getElementById('templateIsPublic').checked
    };

    try {
        const response = await fetch('/api/v1/templates', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${authToken}`
            },
            body: JSON.stringify(templateData)
        });

        if (response.ok) {
            alert('模板创建成功！');
            bootstrap.Modal.getInstance(document.getElementById('templateModal')).hide();
            loadTemplates();
        } else {
            alert('创建失败：' + (await response.text()));
        }
    } catch (error) {
        alert('错误：' + error.message);
    }
}

// 删除模板
async function deleteTemplate(templateId) {
    if (!confirm('确定要删除这个模板吗？')) return;

    try {
        const response = await fetch(`/api/v1/templates/${templateId}`, {
            method: 'DELETE',
            headers: {
                'Authorization': `Bearer ${authToken}`
            }
        });

        if (response.ok) {
            loadTemplates();
        } else {
            alert('删除失败');
        }
    } catch (error) {
        alert('错误：' + error.message);
    }
}

// 加载使用统计
async function loadUsage(days) {
    try {
        const response = await fetch(`/api/v1/usage?days=${days}`, {
            headers: {
                'Authorization': `Bearer ${authToken}`
            }
        });

        if (response.ok) {
            const data = await response.json();

            // 更新图表
            updateUsageChart(data.daily_statistics);
            updateStatusChart(data.summary);

            // 更新热门端点
            updateTopEndpoints(data);
        }
    } catch (error) {
        console.error('加载使用统计失败:', error);
    }
}

// 更新使用量图表
function updateUsageChart(dailyStats) {
    const ctx = document.getElementById('usageChart').getContext('2d');

    const labels = Object.keys(dailyStats);
    const data = labels.map(date => dailyStats[date].requests);
    const errors = labels.map(date => dailyStats[date].errors);

    if (usageChart) {
        usageChart.destroy();
    }

    usageChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [{
                label: '请求总数',
                data: data,
                borderColor: 'rgb(75, 192, 192)',
                backgroundColor: 'rgba(75, 192, 192, 0.2)',
                tension: 0.1
            }, {
                label: '错误数',
                data: errors,
                borderColor: 'rgb(255, 99, 132)',
                backgroundColor: 'rgba(255, 99, 132, 0.2)',
                tension: 0.1
            }]
        },
        options: {
            responsive: true,
            scales: {
                y: {
                    beginAtZero: true
                }
            }
        }
    });
}

// 更新状态图表
function updateStatusChart(summary) {
    const ctx = document.getElementById('statusChart').getContext('2d');

    if (statusChart) {
        statusChart.destroy();
    }

    statusChart = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: ['成功', '失败'],
            datasets: [{
                data: [summary.successful_requests, summary.error_requests],
                backgroundColor: [
                    'rgb(75, 192, 192)',
                    'rgb(255, 99, 132)'
                ]
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false
        }
    });
}

// 更新热门端点
function updateTopEndpoints(data) {
    const container = document.getElementById('topEndpoints');
    // 这里应该有实际的端点统计数据，暂时显示占位符
    container.innerHTML = `
        <li class="list-group-item d-flex justify-content-between">
            <span>/api/v2/format</span>
            <span class="badge bg-primary rounded-pill">${data.summary.total_requests}</span>
        </li>
    `;
}

// 加载API密钥
async function loadApiKeys() {
    // API密钥应该在登录时已经加载
    if (currentTenant) {
        document.getElementById('apiKey').value = currentTenant.api_key || '加载中...';
        document.getElementById('apiSecret').value = currentTenant.api_secret ? '••••••••' : '加载中...';
    }
}

// 复制API密钥
function copyApiKey() {
    const apiKey = document.getElementById('apiKey').value;
    navigator.clipboard.writeText(apiKey).then(() => {
        alert('API密钥已复制到剪贴板');
    });
}

// 切换密钥可见性
function toggleSecretVisibility() {
    const secretInput = document.getElementById('apiSecret');
    const toggle = document.getElementById('secretToggle');

    if (secretInput.type === 'password') {
        // 需要从服务器获取实际的密钥
        regenerateApiKey();
    } else {
        secretInput.type = 'password';
        toggle.className = 'bi bi-eye';
    }
}

// 重新生成API密钥
async function regenerateApiKey() {
    if (!confirm('重新生成API密钥将使旧密钥立即失效，确定要继续吗？')) return;

    try {
        const response = await fetch('/api/v1/tenants/me/regenerate-api-key', {
            method: 'POST',
            headers: {
                'Authorization': `Bearer ${authToken}`
            }
        });

        if (response.ok) {
            const data = await response.json();
            document.getElementById('apiKey').value = data.api_key;
            document.getElementById('apiSecret').value = data.api_secret;
            document.getElementById('apiSecret').type = 'text';
            document.getElementById('secretToggle').className = 'bi bi-eye-slash';

            alert('API密钥已重新生成，请妥善保存！');
        } else {
            alert('重新生成失败');
        }
    } catch (error) {
        alert('错误：' + error.message);
    }
}

// 编辑租户信息
function editTenant() {
    document.getElementById('tenantName').readOnly = false;
    document.getElementById('tenantEmail').readOnly = false;
    document.getElementById('billingPlan').disabled = false;
    document.getElementById('tenantFormActions').classList.remove('d-none');
}

// 创建新租户
function createNewTenant() {
    // 清空表单
    document.getElementById('tenantForm').reset();
    
    // 设置所有字段为可编辑
    document.getElementById('tenantName').readOnly = false;
    document.getElementById('tenantEmail').readOnly = false;
    document.getElementById('billingPlan').disabled = false;
    
    // 显示操作按钮
    document.getElementById('tenantFormActions').classList.remove('d-none');
    
    // 更改提交处理程序为创建模式
    const form = document.getElementById('tenantForm');
    form.onsubmit = async function(e) {
        e.preventDefault();
        
        const tenantData = {
            name: document.getElementById('tenantName').value,
            email: document.getElementById('tenantEmail').value,
            billing_plan: document.getElementById('billingPlan').value
        };
        
        try {
            const response = await fetch('/api/v1/tenants', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'Authorization': `Bearer ${authToken}`
                },
                body: JSON.stringify(tenantData)
            });
            
            if (response.ok) {
                alert('新租户创建成功！');
                cancelEditTenant();
                loadTenantInfo();
            } else {
                const errorData = await response.json();
                alert('创建失败: ' + (errorData.detail || '未知错误'));
            }
        } catch (error) {
            alert('错误：' + error.message);
        }
    };
}

// 取消编辑租户
function cancelEditTenant() {
    document.getElementById('tenantName').readOnly = true;
    document.getElementById('tenantEmail').readOnly = true;
    document.getElementById('billingPlan').disabled = true;
    document.getElementById('tenantFormActions').classList.add('d-none');

    // 恢复原始值
    if (currentTenant) {
        document.getElementById('tenantName').value = currentTenant.name;
        document.getElementById('tenantEmail').value = currentTenant.email;
        document.getElementById('billingPlan').value = currentTenant.billing_plan;
    }
    
    // 恢复表单提交处理程序为更新模式
    const form = document.getElementById('tenantForm');
    form.onsubmit = async function(e) {
        e.preventDefault();

        const updateData = {
            name: document.getElementById('tenantName').value,
            email: document.getElementById('tenantEmail').value,
            billing_plan: document.getElementById('billingPlan').value
        };

        try {
            const response = await fetch('/api/v1/tenants/me', {
                method: 'PUT',
                headers: {
                    'Content-Type': 'application/json',
                    'Authorization': `Bearer ${authToken}`
                },
                body: JSON.stringify(updateData)
            });

            if (response.ok) {
                alert('租户信息更新成功！');
                cancelEditTenant();
                loadTenantInfo();
            } else {
                alert('更新失败');
            }
        } catch (error) {
            alert('错误：' + error.message);
        }
    };
}

// 搜索和过滤器事件监听
document.getElementById('templateSearch').addEventListener('input', loadTemplates);
document.getElementById('templateCategory').addEventListener('change', loadTemplates);
document.getElementById('showPublic').addEventListener('change', loadTemplates);