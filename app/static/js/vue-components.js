// Vue.js Components for Dashboard

// Sidebar Component
const SidebarComponent = {
    props: ['currentSection', 'showMobile'],
    emits: ['section-change', 'close-mobile'],
    template: `
        <nav class="sidebar" :class="{ 'show': showMobile }" id="sidebar">
            <div class="sidebar-header">
                <h4 class="text-white mb-0">
                    <i class="bi bi-speedometer2 me-2"></i>
                    Dashboard
                </h4>
            </div>
            
            <ul class="nav flex-column sidebar-nav p-3">
                <li class="nav-item" v-for="item in menuItems" :key="item.id">
                    <a class="nav-link" 
                       :class="{ active: currentSection === item.id }"
                       href="#" 
                       @click.prevent="selectSection(item.id)">
                        <i :class="item.icon"></i>
                        {{ item.title }}
                    </a>
                </li>
            </ul>
        </nav>
    `,
    data() {
        return {
            menuItems: [
                { id: 'resumen-general', title: 'Resumen General', icon: 'bi bi-house' },
                { id: 'gestion-tareas', title: 'Gestión de Tareas', icon: 'bi bi-list-task' },
                { id: 'datos-extraidos', title: 'Datos Extraídos', icon: 'bi bi-database' },
                { id: 'analisis', title: 'Análisis', icon: 'bi bi-graph-up' },
                { id: 'exportacion', title: 'Exportación', icon: 'bi bi-download' },
                { id: 'configuracion', title: 'Configuración', icon: 'bi bi-gear' }
            ]
        }
    },
    methods: {
        selectSection(sectionId) {
            this.$emit('section-change', sectionId);
            this.$emit('close-mobile');
        }
    }
};

// Statistics Card Component
const StatCardComponent = {
    props: ['title', 'value', 'icon', 'color'],
    template: `
        <div class="col-xl-3 col-md-6 mb-4">
            <div class="card stat-card" :class="color">
                <div class="card-body">
                    <div class="d-flex align-items-center">
                        <div class="flex-grow-1">
                            <p class="stat-number" :class="'text-' + color">{{ value }}</p>
                            <p class="stat-label">{{ title }}</p>
                        </div>
                        <div :class="'text-' + color">
                            <i :class="icon" style="font-size: 2rem;"></i>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    `
};

// Chart Component
const ChartComponent = {
    props: ['chartId', 'title', 'icon', 'chartData'],
    template: `
        <div class="col-lg-6 mb-4">
            <div class="card">
                <div class="card-header">
                    <h5 class="mb-0">
                        <i :class="icon + ' me-2'"></i>
                        {{ title }}
                    </h5>
                </div>
                <div class="card-body">
                    <div class="chart-container">
                        <canvas :id="chartId"></canvas>
                    </div>
                </div>
            </div>
        </div>
    `,
    mounted() {
        this.initChart();
    },
    watch: {
        chartData: {
            handler() {
                this.updateChart();
            },
            deep: true
        }
    },
    data() {
        return {
            chart: null
        }
    },
    methods: {
        initChart() {
            const ctx = document.getElementById(this.chartId);
            if (ctx && this.chartData) {
                this.chart = new Chart(ctx, this.chartData);
            }
        },
        updateChart() {
            if (this.chart && this.chartData) {
                this.chart.data = this.chartData.data;
                this.chart.update();
            }
        }
    },
    beforeUnmount() {
        if (this.chart) {
            this.chart.destroy();
        }
    }
};

// Resumen General Section Component
const ResumenGeneralComponent = {
    props: ['dashboardData', 'isLoading'],
    emits: ['refresh'],
    template: `
        <div class="container-fluid p-4">
            <!-- Statistics Cards -->
            <div class="row mb-4">
                <stat-card-component 
                    v-for="stat in statistics" 
                    :key="stat.id"
                    :title="stat.title"
                    :value="stat.value"
                    :icon="stat.icon"
                    :color="stat.color">
                </stat-card-component>
            </div>

            <!-- Charts Section -->
            <div class="row mb-4">
                <chart-component 
                    chart-id="taskStatusChart"
                    title="Estado de Tareas"
                    icon="bi bi-pie-chart"
                    :chart-data="taskStatusChartData">
                </chart-component>
                
                <chart-component 
                    chart-id="tasksTimelineChart"
                    title="Tareas por Día"
                    icon="bi bi-graph-up"
                    :chart-data="tasksTimelineChartData">
                </chart-component>
            </div>

            <!-- Filter Section -->
            <filter-section-component @apply-filters="applyFilters" @clear-filters="clearFilters"></filter-section-component>
        </div>
    `,
    computed: {
        statistics() {
            return [
                {
                    id: 'total',
                    title: 'Total Tareas',
                    value: this.dashboardData?.totalTasks || 0,
                    icon: 'bi bi-list-task',
                    color: 'primary'
                },
                {
                    id: 'completed',
                    title: 'Completadas',
                    value: this.dashboardData?.completedTasks || 0,
                    icon: 'bi bi-check-circle',
                    color: 'success'
                },
                {
                    id: 'running',
                    title: 'En Ejecución',
                    value: this.dashboardData?.runningTasks || 0,
                    icon: 'bi bi-play-circle',
                    color: 'warning'
                },
                {
                    id: 'extracted',
                    title: 'Datos Extraídos',
                    value: this.dashboardData?.extractedItems || 0,
                    icon: 'bi bi-database',
                    color: 'info'
                }
            ];
        },
        taskStatusChartData() {
            if (!this.dashboardData) return null;
            return {
                type: 'doughnut',
                data: {
                    labels: ['Completadas', 'En Ejecución', 'Pendientes', 'Fallidas'],
                    datasets: [{
                        data: [
                            this.dashboardData.completedTasks || 0,
                            this.dashboardData.runningTasks || 0,
                            this.dashboardData.pendingTasks || 0,
                            this.dashboardData.failedTasks || 0
                        ],
                        backgroundColor: ['#28a745', '#ffc107', '#6c757d', '#dc3545']
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false
                }
            };
        },
        tasksTimelineChartData() {
            if (!this.dashboardData?.timeline) return null;
            return {
                type: 'line',
                data: {
                    labels: this.dashboardData.timeline.labels || [],
                    datasets: [{
                        label: 'Tareas Creadas',
                        data: this.dashboardData.timeline.data || [],
                        borderColor: '#007bff',
                        backgroundColor: 'rgba(0, 123, 255, 0.1)',
                        tension: 0.4
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false
                }
            };
        }
    },
    methods: {
        applyFilters(filters) {
            console.log('Applying filters:', filters);
            // Implement filter logic
        },
        clearFilters() {
            console.log('Clearing filters');
            // Implement clear filters logic
        }
    }
};

// Filter Section Component
const FilterSectionComponent = {
    emits: ['apply-filters', 'clear-filters'],
    template: `
        <div class="filter-section">
            <h5 class="mb-3">
                <i class="bi bi-funnel me-2"></i>
                Filtros
            </h5>
            <div class="row">
                <div class="col-md-3">
                    <label for="filter-status" class="form-label">Estado</label>
                    <select class="form-select" id="filter-status" v-model="filters.status">
                        <option value="">Todos los estados</option>
                        <option value="pending">Pendiente</option>
                        <option value="running">En Ejecución</option>
                        <option value="completed">Completado</option>
                        <option value="failed">Fallido</option>
                    </select>
                </div>
                <div class="col-md-3">
                    <label for="filter-date-from" class="form-label">Fecha desde</label>
                    <input type="date" class="form-control" id="filter-date-from" v-model="filters.dateFrom">
                </div>
                <div class="col-md-3">
                    <label for="filter-date-to" class="form-label">Fecha hasta</label>
                    <input type="date" class="form-control" id="filter-date-to" v-model="filters.dateTo">
                </div>
                <div class="col-md-3">
                    <label for="filter-url" class="form-label">URL</label>
                    <input type="text" class="form-control" id="filter-url" v-model="filters.url" placeholder="Filtrar por URL">
                </div>
            </div>
            <div class="row mt-3">
                <div class="col-12">
                    <button class="btn btn-primary" @click="applyFilters">
                        <i class="bi bi-search me-1"></i>
                        Aplicar Filtros
                    </button>
                    <button class="btn btn-outline-secondary ms-2" @click="clearFilters">
                        <i class="bi bi-x-circle me-1"></i>
                        Limpiar
                    </button>
                </div>
            </div>
        </div>
    `,
    data() {
        return {
            filters: {
                status: '',
                dateFrom: '',
                dateTo: '',
                url: ''
            }
        }
    },
    methods: {
        applyFilters() {
            this.$emit('apply-filters', { ...this.filters });
        },
        clearFilters() {
            this.filters = {
                status: '',
                dateFrom: '',
                dateTo: '',
                url: ''
            };
            this.$emit('clear-filters');
        }
    }
};

// Tasks Management Component
const GestionTareasComponent = {
    props: ['tasks', 'isLoading'],
    emits: ['refresh', 'create-task'],
    template: `
        <div class="container-fluid p-4">
            <div class="task-header">
                <div class="d-flex justify-content-between align-items-center">
                    <div>
                        <h3 class="mb-1 text-primary">📋 Gestión de Tareas de Scraping</h3>
                        <p class="mb-0 text-muted">Administra y monitorea todas las tareas de scraping</p>
                    </div>
                    <button class="btn btn-nueva-tarea" @click="$emit('create-task')">
                        <i class="bi bi-plus-circle me-2"></i>
                        NUEVA TAREA
                    </button>
                </div>
            </div>

            <div class="card table-container">
                <div class="card-header">
                    <h5 class="mb-0">
                        <i class="bi bi-list-task me-2"></i>
                        Tareas Recientes
                    </h5>
                </div>
                <div class="card-body p-0">
                    <div class="loading" v-if="isLoading">
                        <div class="spinner-border text-primary" role="status">
                            <span class="visually-hidden">Cargando tareas...</span>
                        </div>
                        <p class="mt-2">Cargando tareas...</p>
                    </div>
                    
                    <div class="table-responsive" v-else>
                        <table class="table table-hover mb-0">
                            <thead>
                                <tr>
                                    <th>ID</th>
                                    <th>Nombre</th>
                                    <th>Estado</th>
                                    <th>URL</th>
                                    <th>Creada</th>
                                    <th>Actualizada</th>
                                    <th>Acciones</th>
                                </tr>
                            </thead>
                            <tbody>
                                <tr v-for="task in tasks" :key="task.id">
                                    <td>{{ task.id }}</td>
                                    <td>{{ task.name }}</td>
                                    <td>
                                        <span class="badge" :class="getStatusBadgeClass(task.status)">
                                            {{ getStatusText(task.status) }}
                                        </span>
                                    </td>
                                    <td>{{ truncateText(task.url, 30) }}</td>
                                    <td>{{ formatDate(task.created_at) }}</td>
                                    <td>{{ formatDate(task.updated_at) }}</td>
                                    <td>
                                        <button class="btn btn-sm btn-outline-primary me-1" @click="viewTask(task)">
                                            <i class="bi bi-eye"></i>
                                        </button>
                                        <button class="btn btn-sm btn-outline-danger" @click="deleteTask(task.id)">
                                            <i class="bi bi-trash"></i>
                                        </button>
                                    </td>
                                </tr>
                                <tr v-if="!tasks || tasks.length === 0">
                                    <td colspan="7" class="text-center text-muted py-4">
                                        No hay tareas disponibles
                                    </td>
                                </tr>
                            </tbody>
                        </table>
                    </div>
                </div>
            </div>
        </div>
    `,
    methods: {
        getStatusBadgeClass(status) {
            const classes = {
                'pending': 'bg-secondary',
                'running': 'bg-warning',
                'completed': 'bg-success',
                'failed': 'bg-danger'
            };
            return classes[status] || 'bg-secondary';
        },
        getStatusText(status) {
            const texts = {
                'pending': 'Pendiente',
                'running': 'En Ejecución',
                'completed': 'Completado',
                'failed': 'Fallido'
            };
            return texts[status] || 'Desconocido';
        },
        formatDate(dateString) {
            if (!dateString) return '--';
            return new Date(dateString).toLocaleString('es-ES');
        },
        truncateText(text, maxLength) {
            if (!text) return '';
            return text.length > maxLength ? text.substring(0, maxLength) + '...' : text;
        },
        viewTask(task) {
            console.log('Viewing task:', task);
            // Implement view task logic
        },
        deleteTask(taskId) {
            if (confirm('¿Estás seguro de que quieres eliminar esta tarea?')) {
                console.log('Deleting task:', taskId);
                // Implement delete task logic
            }
        }
    }
};

// JSON Modal Component
const JsonModalComponent = {
    props: ['show', 'jsonData'],
    emits: ['close'],
    template: `
        <div class="modal fade" :class="{ show: show }" :style="{ display: show ? 'block' : 'none' }" tabindex="-1">
            <div class="modal-dialog modal-lg">
                <div class="modal-content">
                    <div class="modal-header">
                        <h5 class="modal-title">
                            <i class="bi bi-code-square me-2"></i>
                            Datos JSON
                        </h5>
                        <button type="button" class="btn-close" @click="$emit('close')"></button>
                    </div>
                    <div class="modal-body">
                        <pre class="json-viewer">{{ formattedJson }}</pre>
                    </div>
                    <div class="modal-footer">
                        <button type="button" class="btn btn-secondary" @click="$emit('close')">Cerrar</button>
                        <button type="button" class="btn btn-primary" @click="copyToClipboard">
                            <i class="bi bi-clipboard me-1"></i>
                            Copiar JSON
                        </button>
                    </div>
                </div>
            </div>
        </div>
        <div class="modal-backdrop fade" :class="{ show: show }" v-if="show"></div>
    `,
    computed: {
        formattedJson() {
            return this.jsonData ? JSON.stringify(this.jsonData, null, 2) : '';
        }
    },
    methods: {
        copyToClipboard() {
            navigator.clipboard.writeText(this.formattedJson);
            // Show success message
        }
    }
};

// Create Task Modal Component
const CreateTaskModalComponent = {
    props: ['show'],
    emits: ['close', 'create'],
    template: `
        <div class="modal fade" :class="{ show: show }" :style="{ display: show ? 'block' : 'none' }" tabindex="-1">
            <div class="modal-dialog modal-lg">
                <div class="modal-content">
                    <div class="modal-header">
                        <h5 class="modal-title">
                            <i class="bi bi-plus-circle me-2"></i>
                            Crear Nueva Tarea de Scraping
                        </h5>
                        <button type="button" class="btn-close" @click="$emit('close')"></button>
                    </div>
                    <div class="modal-body">
                        <form @submit.prevent="createTask">
                            <div class="row">
                                <div class="col-md-6">
                                    <div class="mb-3">
                                        <label class="form-label">Nombre de la Tarea *</label>
                                        <input type="text" class="form-control" v-model="taskForm.name" required>
                                    </div>
                                </div>
                                <div class="col-md-6">
                                    <div class="mb-3">
                                        <label class="form-label">Tipo de Tarea</label>
                                        <select class="form-select" v-model="taskForm.type">
                                            <option value="basic">Básico</option>
                                            <option value="advanced">Avanzado</option>
                                            <option value="ecommerce">E-commerce</option>
                                        </select>
                                    </div>
                                </div>
                            </div>
                            
                            <div class="mb-3">
                                <label class="form-label">URL a Scrapear *</label>
                                <input type="url" class="form-control" v-model="taskForm.url" required>
                            </div>
                            
                            <div class="mb-3">
                                <label class="form-label">Descripción</label>
                                <textarea class="form-control" v-model="taskForm.description" rows="2"></textarea>
                            </div>
                        </form>
                    </div>
                    <div class="modal-footer">
                        <button type="button" class="btn btn-secondary" @click="$emit('close')">Cancelar</button>
                        <button type="button" class="btn btn-primary" @click="createTask">
                            <i class="bi bi-plus-circle me-1"></i>
                            Crear Tarea
                        </button>
                    </div>
                </div>
            </div>
        </div>
        <div class="modal-backdrop fade" :class="{ show: show }" v-if="show"></div>
    `,
    data() {
        return {
            taskForm: {
                name: '',
                type: 'basic',
                url: '',
                description: ''
            }
        }
    },
    methods: {
        createTask() {
            this.$emit('create', { ...this.taskForm });
            this.resetForm();
        },
        resetForm() {
            this.taskForm = {
                name: '',
                type: 'basic',
                url: '',
                description: ''
            };
        }
    },
    watch: {
        show(newVal) {
            if (!newVal) {
                this.resetForm();
            }
        }
    }
};

// Simple placeholder components for other sections
const DatosExtraidosComponent = {
    template: `
        <div class="container-fluid p-4">
            <div class="card">
                <div class="card-body">
                    <h4 class="mb-1 text-primary">🗃️ Datos Extraídos</h4>
                    <p class="mb-0 text-muted">Visualiza y gestiona los datos extraídos</p>
                    <div class="alert alert-info mt-3">
                        <i class="bi bi-database me-2"></i>
                        Esta sección mostrará los datos extraídos de las tareas de scraping.
                    </div>
                </div>
            </div>
        </div>
    `
};

const AnalisisComponent = {
    template: `
        <div class="container-fluid p-4">
            <div class="card">
                <div class="card-body">
                    <h4 class="mb-1 text-primary">📊 Análisis</h4>
                    <p class="mb-0 text-muted">Análisis detallado de los datos</p>
                    <div class="alert alert-info mt-3">
                        <i class="bi bi-graph-up me-2"></i>
                        Esta sección contendrá análisis avanzados y métricas detalladas.
                    </div>
                </div>
            </div>
        </div>
    `
};

const ExportacionComponent = {
    emits: ['export-data'],
    template: `
        <div class="container-fluid p-4">
            <div class="card">
                <div class="card-body">
                    <h4 class="mb-1 text-primary">📤 Exportación</h4>
                    <p class="mb-0 text-muted">Exporta datos en diferentes formatos</p>
                    
                    <div class="row mt-4">
                        <div class="col-md-6">
                            <div class="card">
                                <div class="card-header">
                                    <h6 class="mb-0">Exportar Tareas</h6>
                                </div>
                                <div class="card-body">
                                    <button class="btn btn-outline-primary me-2" @click="exportData('tasks', 'json')">
                                        <i class="bi bi-filetype-json me-1"></i>
                                        Exportar Tareas (JSON)
                                    </button>
                                    <button class="btn btn-outline-success" @click="exportData('tasks', 'csv')">
                                        <i class="bi bi-filetype-csv me-1"></i>
                                        Exportar Tareas (CSV)
                                    </button>
                                </div>
                            </div>
                        </div>
                        
                        <div class="col-md-6">
                            <div class="card">
                                <div class="card-header">
                                    <h6 class="mb-0">Exportar Datos Extraídos</h6>
                                </div>
                                <div class="card-body">
                                    <button class="btn btn-outline-primary me-2" @click="exportData('extracted', 'json')">
                                        <i class="bi bi-filetype-json me-1"></i>
                                        Exportar Datos (JSON)
                                    </button>
                                    <button class="btn btn-outline-success" @click="exportData('extracted', 'csv')">
                                        <i class="bi bi-filetype-csv me-1"></i>
                                        Exportar Datos (CSV)
                                    </button>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    `,
    methods: {
        exportData(type, format) {
            this.$emit('export-data', { type, format });
        }
    }
};

const ConfiguracionComponent = {
    template: `
        <div class="container-fluid p-4">
            <div class="card">
                <div class="card-body">
                    <h4 class="mb-1 text-primary">⚙️ Configuración</h4>
                    <p class="mb-0 text-muted">Ajusta las preferencias del sistema</p>
                    <div class="alert alert-info mt-3">
                        <i class="bi bi-gear me-2"></i>
                        Esta sección contendrá las opciones de configuración del sistema.
                    </div>
                </div>
            </div>
        </div>
    `
};

// Export components for use in main app
window.VueComponents = {
    SidebarComponent,
    StatCardComponent,
    ChartComponent,
    ResumenGeneralComponent,
    FilterSectionComponent,
    GestionTareasComponent,
    JsonModalComponent,
    CreateTaskModalComponent,
    DatosExtraidosComponent,
    AnalisisComponent,
    ExportacionComponent,
    ConfiguracionComponent
};