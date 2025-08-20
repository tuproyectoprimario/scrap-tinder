// Vue.js Main Application
const { createApp } = Vue;

// Main Vue Application
const DashboardApp = {
    data() {
        return {
            // Navigation state
            currentSection: 'resumen-general',
            showMobileMenu: false,
            
            // Loading states
            isLoading: false,
            lastUpdate: '--:--:--',
            
            // Data
            dashboardData: {
                totalTasks: 0,
                completedTasks: 0,
                runningTasks: 0,
                pendingTasks: 0,
                failedTasks: 0,
                extractedItems: 0,
                timeline: {
                    labels: [],
                    data: []
                }
            },
            tasks: [],
            extractedData: [],
            
            // Modal states
            showJsonModal: false,
            currentJsonData: null,
            showCreateTaskModal: false,
            
            // App title
            title: 'Sistema de Scraping Dashboard'
        }
    },
    
    computed: {
        currentSectionTitle() {
            const titles = {
                'resumen-general': 'Resumen General',
                'gestion-tareas': 'Gestión de Tareas',
                'datos-extraidos': 'Datos Extraídos',
                'analisis': 'Análisis',
                'exportacion': 'Exportación',
                'configuracion': 'Configuración'
            };
            return titles[this.currentSection] || 'Dashboard';
        },
        
        currentSectionComponent() {
            const components = {
                'resumen-general': 'ResumenGeneralComponent',
                'gestion-tareas': 'GestionTareasComponent',
                'datos-extraidos': 'DatosExtraidosComponent',
                'analisis': 'AnalisisComponent',
                'exportacion': 'ExportacionComponent',
                'configuracion': 'ConfiguracionComponent'
            };
            return components[this.currentSection] || 'ResumenGeneralComponent';
        }
    },
    
    methods: {
        // Navigation methods
        changeSection(sectionId) {
            this.currentSection = sectionId;
            this.updateBreadcrumb();
        },
        
        toggleMobileMenu() {
            this.showMobileMenu = !this.showMobileMenu;
        },
        
        closeMobileMenu() {
            this.showMobileMenu = false;
        },
        
        updateBreadcrumb() {
            // Update breadcrumb for mobile view
            const breadcrumbElement = document.querySelector('.breadcrumb-item.active');
            if (breadcrumbElement) {
                breadcrumbElement.textContent = this.currentSectionTitle;
            }
        },
        
        // Data loading methods
        async refreshData() {
            this.isLoading = true;
            this.updateLastUpdateTime();
            
            try {
                await Promise.all([
                    this.loadDashboardData(),
                    this.loadTasks(),
                    this.loadExtractedData()
                ]);
            } catch (error) {
                console.error('Error refreshing data:', error);
                this.showAlert('Error al actualizar los datos', 'danger');
            } finally {
                this.isLoading = false;
            }
        },
        
        async loadDashboardData() {
            try {
                const response = await fetch('/api/dashboard/stats');
                if (response.ok) {
                    const data = await response.json();
                    this.dashboardData = {
                        ...this.dashboardData,
                        ...data
                    };
                }
            } catch (error) {
                console.error('Error loading dashboard data:', error);
                // Use mock data for development
                this.dashboardData = {
                    totalTasks: 15,
                    completedTasks: 8,
                    runningTasks: 3,
                    pendingTasks: 2,
                    failedTasks: 2,
                    extractedItems: 1250,
                    timeline: {
                        labels: ['Lun', 'Mar', 'Mié', 'Jue', 'Vie', 'Sáb', 'Dom'],
                        data: [12, 19, 3, 5, 2, 3, 9]
                    }
                };
            }
        },
        
        async loadTasks() {
            try {
                const response = await fetch('/api/tasks');
                if (response.ok) {
                    const data = await response.json();
                    this.tasks = data.tasks || [];
                }
            } catch (error) {
                console.error('Error loading tasks:', error);
                // Use mock data for development
                this.tasks = [
                    {
                        id: 1,
                        name: 'Scraping E-commerce',
                        status: 'completed',
                        url: 'https://example-shop.com',
                        created_at: '2024-01-15T10:30:00Z',
                        updated_at: '2024-01-15T11:45:00Z'
                    },
                    {
                        id: 2,
                        name: 'News Articles',
                        status: 'running',
                        url: 'https://news-site.com',
                        created_at: '2024-01-15T09:15:00Z',
                        updated_at: '2024-01-15T12:00:00Z'
                    },
                    {
                        id: 3,
                        name: 'Product Catalog',
                        status: 'pending',
                        url: 'https://catalog-site.com',
                        created_at: '2024-01-15T08:00:00Z',
                        updated_at: '2024-01-15T08:00:00Z'
                    }
                ];
            }
        },
        
        async loadExtractedData() {
            try {
                const response = await fetch('/api/extracted-data');
                if (response.ok) {
                    const data = await response.json();
                    this.extractedData = data.items || [];
                }
            } catch (error) {
                console.error('Error loading extracted data:', error);
                // Use mock data for development
                this.extractedData = [];
            }
        },
        
        // Task management methods
        async createTask(taskData) {
            try {
                const response = await fetch('/api/tasks', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json'
                    },
                    body: JSON.stringify(taskData)
                });
                
                if (response.ok) {
                    this.showAlert('Tarea creada exitosamente', 'success');
                    this.closeCreateTaskModal();
                    await this.loadTasks();
                    await this.loadDashboardData();
                } else {
                    throw new Error('Error creating task');
                }
            } catch (error) {
                console.error('Error creating task:', error);
                this.showAlert('Error al crear la tarea', 'danger');
            }
        },
        
        async deleteTask(taskId) {
            try {
                const response = await fetch(`/api/tasks/${taskId}`, {
                    method: 'DELETE'
                });
                
                if (response.ok) {
                    this.showAlert('Tarea eliminada exitosamente', 'success');
                    await this.loadTasks();
                    await this.loadDashboardData();
                } else {
                    throw new Error('Error deleting task');
                }
            } catch (error) {
                console.error('Error deleting task:', error);
                this.showAlert('Error al eliminar la tarea', 'danger');
            }
        },
        
        // Modal methods
        showJsonData(data) {
            this.currentJsonData = data;
            this.showJsonModal = true;
        },
        
        closeJsonModal() {
            this.showJsonModal = false;
            this.currentJsonData = null;
        },
        
        openCreateTaskModal() {
            this.showCreateTaskModal = true;
        },
        
        closeCreateTaskModal() {
            this.showCreateTaskModal = false;
        },
        
        handleCreateTask(taskData) {
            this.createTask(taskData);
        },
        
        // Export methods
        async exportData({ type, format }) {
            try {
                const response = await fetch(`/api/export/${type}?format=${format}`);
                if (response.ok) {
                    const blob = await response.blob();
                    const url = window.URL.createObjectURL(blob);
                    const a = document.createElement('a');
                    a.href = url;
                    a.download = `${type}_export.${format}`;
                    document.body.appendChild(a);
                    a.click();
                    window.URL.revokeObjectURL(url);
                    document.body.removeChild(a);
                    
                    this.showAlert(`Datos exportados exitosamente en formato ${format.toUpperCase()}`, 'success');
                } else {
                    throw new Error('Export failed');
                }
            } catch (error) {
                console.error('Error exporting data:', error);
                this.showAlert('Error al exportar los datos', 'danger');
            }
        },
        
        // Utility methods
        updateLastUpdateTime() {
            const now = new Date();
            this.lastUpdate = now.toLocaleTimeString('es-ES');
        },
        
        showAlert(message, type = 'info') {
            // Create and show Bootstrap alert
            const alertContainer = document.createElement('div');
            alertContainer.className = `alert alert-${type} alert-dismissible fade show position-fixed`;
            alertContainer.style.cssText = 'top: 20px; right: 20px; z-index: 9999; min-width: 300px;';
            alertContainer.innerHTML = `
                ${message}
                <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
            `;
            
            document.body.appendChild(alertContainer);
            
            // Auto-remove after 5 seconds
            setTimeout(() => {
                if (alertContainer.parentNode) {
                    alertContainer.parentNode.removeChild(alertContainer);
                }
            }, 5000);
        },
        
        // Format utilities
        formatDate(dateString) {
            if (!dateString) return '--';
            return new Date(dateString).toLocaleString('es-ES');
        },
        
        truncateText(text, maxLength) {
            if (!text) return '';
            return text.length > maxLength ? text.substring(0, maxLength) + '...' : text;
        },
        
        getStatusBadge(status) {
            const badges = {
                'pending': 'bg-secondary',
                'running': 'bg-warning',
                'completed': 'bg-success',
                'failed': 'bg-danger'
            };
            return badges[status] || 'bg-secondary';
        }
    },
    
    // Lifecycle hooks
    async mounted() {
        // Initialize the application
        console.log('Dashboard Vue.js App initialized');
        
        // Load initial data
        await this.refreshData();
        
        // Set up auto-refresh every 30 seconds
        setInterval(() => {
            if (!this.isLoading) {
                this.refreshData();
            }
        }, 30000);
        
        // Handle mobile menu overlay clicks
        document.addEventListener('click', (e) => {
            if (e.target.classList.contains('mobile-overlay')) {
                this.closeMobileMenu();
            }
        });
        
        // Handle escape key for modals
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape') {
                if (this.showJsonModal) {
                    this.closeJsonModal();
                }
                if (this.showCreateTaskModal) {
                    this.closeCreateTaskModal();
                }
                if (this.showMobileMenu) {
                    this.closeMobileMenu();
                }
            }
        });
    },
    
    // Register components
    components: {
        'sidebar-component': window.VueComponents.SidebarComponent,
        'stat-card-component': window.VueComponents.StatCardComponent,
        'chart-component': window.VueComponents.ChartComponent,
        'ResumenGeneralComponent': window.VueComponents.ResumenGeneralComponent,
        'filter-section-component': window.VueComponents.FilterSectionComponent,
        'GestionTareasComponent': window.VueComponents.GestionTareasComponent,
        'json-modal-component': window.VueComponents.JsonModalComponent,
        'create-task-modal-component': window.VueComponents.CreateTaskModalComponent,
        'DatosExtraidosComponent': window.VueComponents.DatosExtraidosComponent,
        'AnalisisComponent': window.VueComponents.AnalisisComponent,
        'ExportacionComponent': window.VueComponents.ExportacionComponent,
        'ConfiguracionComponent': window.VueComponents.ConfiguracionComponent
    }
};

// Create and mount the Vue application
const app = createApp(DashboardApp);
app.mount('#app');

// Add some CSS for animations
const style = document.createElement('style');
style.textContent = `
    .spin {
        animation: spin 1s linear infinite;
    }
    
    @keyframes spin {
        from { transform: rotate(0deg); }
        to { transform: rotate(360deg); }
    }
    
    .mobile-overlay.show {
        opacity: 1;
        visibility: visible;
    }
    
    .sidebar.show {
        transform: translateX(0);
    }
    
    .modal.show {
        opacity: 1;
    }
    
    .modal-backdrop.show {
        opacity: 0.5;
    }
    
    .fade {
        transition: opacity 0.15s linear;
    }
    
    .alert {
        animation: slideInRight 0.3s ease-out;
    }
    
    @keyframes slideInRight {
        from {
            transform: translateX(100%);
            opacity: 0;
        }
        to {
            transform: translateX(0);
            opacity: 1;
        }
    }
`;
document.head.appendChild(style);

console.log('Vue.js Dashboard Application loaded successfully');