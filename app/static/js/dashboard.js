// Dashboard JavaScript - Archivo separado

// Variables globales
let currentJsonData = null;
let jsonEditor = null;
let taskStatusChart = null;
let tasksTimelineChart = null;
let currentPage = 1;
let currentDataPage = 1;
const itemsPerPage = 10;

// Inicialización
document.addEventListener('DOMContentLoaded', function() {
    initializeCharts();
    loadDashboardData();
    initializeNavigation();
    
    // Auto-refresh cada 30 segundos
    setInterval(loadDashboardData, 30000);
    
    // Configurar fecha por defecto (últimos 7 días)
    const today = new Date();
    const weekAgo = new Date(today.getTime() - 7 * 24 * 60 * 60 * 1000);
    document.getElementById('filter-date-from').value = weekAgo.toISOString().split('T')[0];
    document.getElementById('filter-date-to').value = today.toISOString().split('T')[0];
});

// Inicializar navegación del menú
function initializeNavigation() {
    // Agregar event listeners a los enlaces del menú
    const menuLinks = document.querySelectorAll('.sidebar-nav a[data-section]');
    menuLinks.forEach(link => {
        link.addEventListener('click', function(e) {
            e.preventDefault();
            const sectionId = this.getAttribute('data-section');
            showSection(sectionId);
            updateActiveMenuItem(this);
            updateBreadcrumb(this.textContent.trim());
        });
    });

    // Manejar toggle del sidebar en móvil
    const mobileToggle = document.getElementById('mobile-sidebar-toggle');
    const sidebar = document.getElementById('sidebar');
    const overlay = document.getElementById('mobile-overlay');

    if (mobileToggle) {
        mobileToggle.addEventListener('click', function() {
            sidebar.classList.toggle('show');
            overlay.classList.toggle('show');
        });
    }

    if (overlay) {
        overlay.addEventListener('click', function() {
            sidebar.classList.remove('show');
            overlay.classList.remove('show');
        });
    }

    // Mostrar la sección por defecto (resumen general)
    showSection('resumen-general');
}

// Mostrar sección específica
function showSection(sectionId) {
    // Ocultar todas las secciones
    const allSections = document.querySelectorAll('.section-content');
    allSections.forEach(section => {
        section.style.display = 'none';
    });

    // Mostrar la sección seleccionada
    const targetSection = document.getElementById(sectionId);
    if (targetSection) {
        targetSection.style.display = 'block';
    }

    // Cargar datos específicos según la sección
    switch(sectionId) {
        case 'datos-extraidos':
            loadExtractedData();
            break;
        case 'gestion-tareas':
            loadTasks();
            break;
        case 'resumen-general':
            loadDashboardData();
            break;
    }
}

// Actualizar elemento activo del menú
function updateActiveMenuItem(activeLink) {
    // Remover clase active de todos los enlaces
    const allLinks = document.querySelectorAll('.sidebar-nav a');
    allLinks.forEach(link => {
        link.classList.remove('active');
    });

    // Agregar clase active al enlace seleccionado
    activeLink.classList.add('active');
}

// Actualizar breadcrumb
function updateBreadcrumb(sectionName) {
    const breadcrumbCurrent = document.querySelector('.breadcrumb-item.active');
    if (breadcrumbCurrent) {
        breadcrumbCurrent.textContent = sectionName;
    }
}

// Inicializar gráficos
function initializeCharts() {
    // Gráfico de estado de tareas
    const taskStatusCtx = document.getElementById('taskStatusChart').getContext('2d');
    taskStatusChart = new Chart(taskStatusCtx, {
        type: 'doughnut',
        data: {
            labels: ['Completadas', 'En Ejecución', 'Pendientes', 'Fallidas'],
            datasets: [{
                data: [0, 0, 0, 0],
                backgroundColor: [
                    'var(--success-color)',
                    'var(--warning-color)',
                    'var(--info-color)',
                    'var(--danger-color)'
                ],
                borderWidth: 0
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'bottom'
                }
            }
        }
    });

    // Gráfico de línea temporal
    const tasksTimelineCtx = document.getElementById('tasksTimelineChart').getContext('2d');
    tasksTimelineChart = new Chart(tasksTimelineCtx, {
        type: 'line',
        data: {
            labels: [],
            datasets: [{
                label: 'Tareas Creadas',
                data: [],
                borderColor: 'var(--primary-color)',
                backgroundColor: 'rgba(37, 99, 235, 0.1)',
                tension: 0.4,
                fill: true
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                y: {
                    beginAtZero: true,
                    ticks: {
                        stepSize: 1
                    }
                }
            },
            plugins: {
                legend: {
                    display: false
                }
            }
        }
    });
}

// Cargar datos del dashboard
async function loadDashboardData() {
    try {
        showRefreshIndicator();
        
        // Cargar estadísticas
        const statsResponse = await fetch('/dashboard/api/stats');
        const stats = await statsResponse.json();
        updateStatistics(stats);
        updateCharts(stats);
        
        // Cargar tareas
        await loadTasks();
        
        // Cargar datos extraídos
        await loadExtractedData();
        
        updateLastUpdateTime();
        
    } catch (error) {
        console.error('Error cargando datos del dashboard:', error);
        showAlert('Error cargando datos del dashboard', 'danger');
    } finally {
        hideRefreshIndicator();
    }
}

// Actualizar estadísticas
function updateStatistics(stats) {
    document.getElementById('total-tasks').textContent = stats.total_tasks || 0;
    document.getElementById('completed-tasks').textContent = stats.completed_tasks || 0;
    document.getElementById('running-tasks').textContent = stats.running_tasks || 0;
    document.getElementById('extracted-items').textContent = stats.extracted_items || 0;
}

// Actualizar gráficos
function updateCharts(stats) {
    // Actualizar gráfico de estado
    taskStatusChart.data.datasets[0].data = [
        stats.completed_tasks || 0,
        stats.running_tasks || 0,
        stats.pending_tasks || 0,
        stats.failed_tasks || 0
    ];
    taskStatusChart.update();

    // Actualizar gráfico de línea temporal
    if (stats.tasks_by_day) {
        tasksTimelineChart.data.labels = stats.tasks_by_day.map(item => item.date);
        tasksTimelineChart.data.datasets[0].data = stats.tasks_by_day.map(item => item.count);
        tasksTimelineChart.update();
    }
}

// Cargar tareas
async function loadTasks(page = 1) {
    try {
        document.getElementById('tasks-loading').style.display = 'block';
        
        const params = new URLSearchParams({
            page: page,
            page_size: itemsPerPage
        });
        
        // Aplicar filtros
        const status = document.getElementById('filter-status').value;
        const dateFrom = document.getElementById('filter-date-from').value;
        const dateTo = document.getElementById('filter-date-to').value;
        const url = document.getElementById('filter-url').value;
        
        if (status) params.append('status', status);
        if (dateFrom) params.append('date_from', dateFrom);
        if (dateTo) params.append('date_to', dateTo);
        if (url) params.append('url', url);
        
        const response = await fetch(`/dashboard/api/tasks?${params}`);
        
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        const data = await response.json();
        
        // Validar que data.data sea un array
        const tasks = Array.isArray(data.data) ? data.data : [];
        renderTasksTable(tasks);
        renderPagination('tasks-pagination', data.total || 0, page, loadTasks);
        currentPage = page;
        
    } catch (error) {
        console.error('Error cargando tareas:', error);
        showAlert('Error cargando tareas', 'danger');
    } finally {
        document.getElementById('tasks-loading').style.display = 'none';
    }
}

// Renderizar tabla de tareas
function renderTasksTable(tasks) {
    const tbody = document.getElementById('tasks-tbody');
    tbody.innerHTML = '';
    
    if (tasks.length === 0) {
        tbody.innerHTML = `
            <tr>
                <td colspan="7" class="text-center text-muted py-4">
                    <i class="bi bi-inbox display-4"></i>
                    <p class="mt-2">No se encontraron tareas</p>
                </td>
            </tr>
        `;
        return;
    }
    
    tasks.forEach(task => {
        const row = document.createElement('tr');
        row.innerHTML = `
            <td><code>${task.id}</code></td>
            <td>${task.name || 'Sin nombre'}</td>
            <td>${getStatusBadge(task.status)}</td>
            <td>
                <a href="${task.url}" target="_blank" class="text-decoration-none">
                    ${truncateText(task.url, 40)}
                    <i class="bi bi-box-arrow-up-right ms-1"></i>
                </a>
            </td>
            <td>${formatDate(task.created_at)}</td>
            <td>${formatDate(task.updated_at)}</td>
            <td>
                <div class="btn-group btn-group-sm">
                    ${task.status === 'pending' ? `
                        <button class="btn btn-outline-success" onclick="startTask('${task.id}')" title="Iniciar tarea">
                            <i class="bi bi-play-fill"></i>
                        </button>
                    ` : ''}
                    <button class="btn btn-outline-primary" onclick="viewTaskDetails('${task.id}')" title="Ver detalles">
                        <i class="bi bi-eye"></i>
                    </button>
                    <button class="btn btn-outline-info" onclick="viewTaskResults('${task.id}')" title="Ver resultados">
                        <i class="bi bi-file-text"></i>
                    </button>
                    ${task.status !== 'running' ? `
                        <button class="btn btn-outline-danger" onclick="deleteTask('${task.id}')" title="Eliminar">
                            <i class="bi bi-trash"></i>
                        </button>
                    ` : ''}
                </div>
            </td>
        `;
        tbody.appendChild(row);
    });
}

// Cargar datos extraídos
async function loadExtractedData(page = 1) {
    try {
        document.getElementById('data-loading').style.display = 'block';
        
        const params = new URLSearchParams({
            page: page,
            page_size: itemsPerPage
        });
        
        // Aplicar filtros
        const dateFrom = document.getElementById('filter-date-from').value;
        const dateTo = document.getElementById('filter-date-to').value;
        const url = document.getElementById('filter-url').value;
        
        if (dateFrom) params.append('date_from', dateFrom);
        if (dateTo) params.append('date_to', dateTo);
        if (url) params.append('url', url);
        
        const response = await fetch(`/dashboard/api/extracted-data?${params}`);
        
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        const data = await response.json();
        
        // Validar que data.data sea un array
        const items = Array.isArray(data.data) ? data.data : [];
        renderDataTable(items);
        renderPagination('data-pagination', data.total || 0, page, loadExtractedData);
        currentDataPage = page;
        
    } catch (error) {
        console.error('Error cargando datos extraídos:', error);
        showAlert('Error cargando datos extraídos', 'danger');
    } finally {
        document.getElementById('data-loading').style.display = 'none';
    }
}

// Renderizar tabla de datos
function renderDataTable(items) {
    const tbody = document.getElementById('data-tbody');
    tbody.innerHTML = '';
    
    if (items.length === 0) {
        tbody.innerHTML = `
            <tr>
                <td colspan="7" class="text-center text-muted py-4">
                    <i class="bi bi-database display-4"></i>
                    <p class="mt-2">No se encontraron datos extraídos</p>
                </td>
            </tr>
        `;
        return;
    }
    
    items.forEach(item => {
        const row = document.createElement('tr');
        row.innerHTML = `
            <td><code>${item.id}</code></td>
            <td><code>${item.task_id}</code></td>
            <td>
                <a href="${item.url}" target="_blank" class="text-decoration-none">
                    ${truncateText(item.url, 30)}
                    <i class="bi bi-box-arrow-up-right ms-1"></i>
                </a>
            </td>
            <td><span class="badge bg-secondary">${item.data_type || 'N/A'}</span></td>
            <td>${item.description || 'Sin descripción'}</td>
            <td>${formatDate(item.extracted_at)}</td>
            <td>
                <div class="btn-group btn-group-sm">
                    <button class="btn btn-outline-primary" onclick="viewJsonData('${item.id}')" title="Ver JSON">
                        <i class="bi bi-code-square"></i>
                    </button>
                    <button class="btn btn-outline-success" onclick="downloadItem('${item.id}')" title="Descargar">
                        <i class="bi bi-download"></i>
                    </button>
                </div>
            </td>
        `;
        tbody.appendChild(row);
    });
}

// Renderizar paginación
function renderPagination(containerId, total, currentPage, loadFunction) {
    const container = document.getElementById(containerId);
    const totalPages = Math.ceil(total / itemsPerPage);
    
    if (totalPages <= 1) {
        container.innerHTML = '';
        return;
    }
    
    let html = '';
    
    // Botón anterior
    html += `
        <li class="page-item ${currentPage === 1 ? 'disabled' : ''}">
            <a class="page-link" href="#" onclick="event.preventDefault(); ${loadFunction.name}(${currentPage - 1})">
                <i class="bi bi-chevron-left"></i>
            </a>
        </li>
    `;
    
    // Páginas
    const startPage = Math.max(1, currentPage - 2);
    const endPage = Math.min(totalPages, currentPage + 2);
    
    if (startPage > 1) {
        html += `<li class="page-item"><a class="page-link" href="#" onclick="event.preventDefault(); ${loadFunction.name}(1)">1</a></li>`;
        if (startPage > 2) {
            html += `<li class="page-item disabled"><span class="page-link">...</span></li>`;
        }
    }
    
    for (let i = startPage; i <= endPage; i++) {
        html += `
            <li class="page-item ${i === currentPage ? 'active' : ''}">
                <a class="page-link" href="#" onclick="event.preventDefault(); ${loadFunction.name}(${i})">${i}</a>
            </li>
        `;
    }
    
    if (endPage < totalPages) {
        if (endPage < totalPages - 1) {
            html += `<li class="page-item disabled"><span class="page-link">...</span></li>`;
        }
        html += `<li class="page-item"><a class="page-link" href="#" onclick="event.preventDefault(); ${loadFunction.name}(${totalPages})">${totalPages}</a></li>`;
    }
    
    // Botón siguiente
    html += `
        <li class="page-item ${currentPage === totalPages ? 'disabled' : ''}">
            <a class="page-link" href="#" onclick="event.preventDefault(); ${loadFunction.name}(${currentPage + 1})">
                <i class="bi bi-chevron-right"></i>
            </a>
        </li>
    `;
    
    container.innerHTML = html;
}

// Funciones de utilidad
function getStatusBadge(status) {
    const badges = {
        'pending': '<span class="badge bg-secondary">Pendiente</span>',
        'running': '<span class="badge bg-warning">En Ejecución</span>',
        'completed': '<span class="badge bg-success">Completado</span>',
        'failed': '<span class="badge bg-danger">Fallido</span>'
    };
    return badges[status] || '<span class="badge bg-secondary">Desconocido</span>';
}

function formatDate(dateString) {
    if (!dateString) return 'N/A';
    const date = new Date(dateString);
    return date.toLocaleString('es-ES', {
        year: 'numeric',
        month: '2-digit',
        day: '2-digit',
        hour: '2-digit',
        minute: '2-digit'
    });
}

function truncateText(text, maxLength) {
    if (!text) return 'N/A';
    return text.length > maxLength ? text.substring(0, maxLength) + '...' : text;
}

function updateLastUpdateTime() {
    const now = new Date();
    document.getElementById('last-update').textContent = now.toLocaleTimeString('es-ES');
}

function showRefreshIndicator() {
    document.getElementById('refresh-alert').classList.remove('d-none');
}

function hideRefreshIndicator() {
    document.getElementById('refresh-alert').classList.add('d-none');
}

function showAlert(message, type = 'info') {
    // Implementar sistema de alertas
    console.log(`${type.toUpperCase()}: ${message}`);
}

// Funciones de interacción
function refreshData() {
    loadDashboardData();
}

function applyFilters() {
    currentPage = 1;
    currentDataPage = 1;
    loadTasks(1);
    loadExtractedData(1);
}

function clearFilters() {
    document.getElementById('filter-status').value = '';
    document.getElementById('filter-date-from').value = '';
    document.getElementById('filter-date-to').value = '';
    document.getElementById('filter-url').value = '';
    applyFilters();
}

async function viewTaskDetails(taskId) {
    try {
        const response = await fetch(`/dashboard/api/tasks/${taskId}/status`);
        const task = await response.json();
        
        currentJsonData = task;
        showJsonModal('Detalles de la Tarea');
        
    } catch (error) {
        console.error('Error obteniendo detalles de la tarea:', error);
        showAlert('Error obteniendo detalles de la tarea', 'danger');
    }
}

async function viewTaskResults(taskId) {
    try {
        const response = await fetch(`/dashboard/api/tasks/${taskId}/results`);
        const results = await response.json();
        
        currentJsonData = results;
        showJsonModal('Resultados de la Tarea');
        
    } catch (error) {
        console.error('Error obteniendo resultados de la tarea:', error);
        showAlert('Error obteniendo resultados de la tarea', 'danger');
    }
}

async function deleteTask(taskId) {
    if (!confirm('¿Estás seguro de que quieres eliminar esta tarea?')) {
        return;
    }
    
    try {
        const response = await fetch(`/dashboard/api/tasks/${taskId}`, {
            method: 'DELETE'
        });
        
        if (response.ok) {
            showAlert('Tarea eliminada correctamente', 'success');
            loadTasks(currentPage);
            loadDashboardData();
        } else {
            throw new Error('Error eliminando la tarea');
        }
        
    } catch (error) {
        console.error('Error eliminando tarea:', error);
        showAlert('Error eliminando la tarea', 'danger');
    }
}

async function viewJsonData(itemId) {
    try {
        const response = await fetch(`/dashboard/api/extracted-data/${itemId}`);
        const item = await response.json();
        
        currentJsonData = item.data;
        showJsonModal('Datos Extraídos');
        
    } catch (error) {
        console.error('Error obteniendo datos JSON:', error);
        showAlert('Error obteniendo datos JSON', 'danger');
    }
}

function showJsonModal(title) {
    document.querySelector('#jsonModal .modal-title').innerHTML = `
        <i class="bi bi-code-square me-2"></i>
        ${title}
    `;
    
    // Inicializar editor JSON
    const container = document.getElementById('json-viewer');
    container.innerHTML = '';
    
    const options = {
        mode: 'view',
        modes: ['view', 'tree'],
        search: true,
        navigationBar: false
    };
    
    jsonEditor = new JSONEditor(container, options);
    jsonEditor.set(currentJsonData);
    
    const modal = new bootstrap.Modal(document.getElementById('jsonModal'));
    modal.show();
}

function copyJsonToClipboard() {
    if (currentJsonData) {
        navigator.clipboard.writeText(JSON.stringify(currentJsonData, null, 2))
            .then(() => showAlert('JSON copiado al portapapeles', 'success'))
            .catch(() => showAlert('Error copiando JSON', 'danger'));
    }
}

async function downloadItem(itemId) {
    try {
        const response = await fetch(`/dashboard/api/extracted-data/${itemId}`);
        const item = await response.json();
        
        const dataStr = JSON.stringify(item.data, null, 2);
        const dataBlob = new Blob([dataStr], {type: 'application/json'});
        
        const url = URL.createObjectURL(dataBlob);
        const link = document.createElement('a');
        link.href = url;
        link.download = `extracted_data_${itemId}.json`;
        link.click();
        
        URL.revokeObjectURL(url);
        
    } catch (error) {
        console.error('Error descargando datos:', error);
        showAlert('Error descargando datos', 'danger');
    }
}

async function exportData(type, format) {
    try {
        const response = await fetch(`/dashboard/api/export?type=${type}&format=${format}`);
        
        if (!response.ok) {
            throw new Error('Error exportando datos');
        }
        
        const blob = await response.blob();
        const url = URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = url;
        link.download = `${type}_export.${format}`;
        link.click();
        
        URL.revokeObjectURL(url);
        showAlert('Datos exportados correctamente', 'success');
        
    } catch (error) {
        console.error('Error exportando datos:', error);
        showAlert('Error exportando datos', 'danger');
    }
}

// Función para crear nueva tarea
async function createTask() {
    try {
        const form = document.getElementById('createTaskForm');
        const formData = new FormData(form);
        
        const taskData = {
            name: formData.get('taskName'),
            url: formData.get('taskUrl'),
            task_type: formData.get('taskType'),
            description: formData.get('taskDescription'),
            selectors: {
                title: formData.get('titleSelector') || '',
                description: formData.get('descriptionSelector') || '',
                price: formData.get('priceSelector') || ''
            }
        };
        
        const response = await fetch('/dashboard/api/tasks', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(taskData)
        });
        
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Error creando la tarea');
        }
        
        const result = await response.json();
        
        // Cerrar modal
        const modal = bootstrap.Modal.getInstance(document.getElementById('createTaskModal'));
        modal.hide();
        
        // Limpiar formulario
        form.reset();
        
        // Mostrar mensaje de éxito
        showAlert(`Tarea "${result.name}" creada exitosamente`, 'success');
        
        // Recargar lista de tareas
        await loadTasks();
        
    } catch (error) {
        console.error('Error creando tarea:', error);
        showAlert(error.message || 'Error creando la tarea', 'danger');
    }
}

// Función para iniciar tarea
async function startTask(taskId) {
    try {
        const response = await fetch(`/dashboard/api/tasks/${taskId}/start`, {
            method: 'POST'
        });
        
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Error iniciando la tarea');
        }
        
        const result = await response.json();
        showAlert(result.message, 'success');
        
        // Recargar lista de tareas
        await loadTasks();
        
    } catch (error) {
        console.error('Error iniciando tarea:', error);
        showAlert(error.message || 'Error iniciando la tarea', 'danger');
    }
}