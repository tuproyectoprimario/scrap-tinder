# Dashboard Navigation Menu - Documentación Técnica

## Análisis de Requerimientos

**Objetivo:** Crear un sistema de navegación por menú para el dashboard que permita moverse entre las diferentes secciones card-body de manera fluida y organizada.

**Secciones Identificadas:**
1. **Estadísticas Principales** - Tarjetas con métricas clave
2. **Gráficos** - Visualizaciones de estado de tareas y timeline
3. **Filtros** - Controles de filtrado de datos
4. **Gestión de Tareas** - Tabla de tareas con acciones
5. **Datos Extraídos** - Tabla de datos extraídos
6. **Exportación** - Herramientas de exportación

## Diagramas de Arquitectura

### 1. Diagrama de Casos de Uso

```mermaid
graph TB
    User[👤 Usuario]
    
    User --> UC1[Navegar entre secciones]
    User --> UC2[Ver estadísticas]
    User --> UC3[Filtrar datos]
    User --> UC4[Gestionar tareas]
    User --> UC5[Ver datos extraídos]
    User --> UC6[Exportar información]
    
    UC1 --> UC1a[Usar menú lateral]
    UC1 --> UC1b[Usar navegación rápida]
    UC1 --> UC1c[Usar breadcrumbs]
    
    UC4 --> UC4a[Crear nueva tarea]
    UC4 --> UC4b[Iniciar tarea]
    UC4 --> UC4c[Ver detalles]
```

### 2. Diagrama de Actividad

```mermaid
flowchart TD
    Start([Inicio - Cargar Dashboard]) --> LoadStats[Cargar Estadísticas]
    LoadStats --> ShowMenu[Mostrar Menú de Navegación]
    ShowMenu --> WaitUser{Esperar Acción del Usuario}
    
    WaitUser --> ClickMenu[Click en Menú]
    WaitUser --> ClickTab[Click en Tab]
    WaitUser --> ClickFilter[Aplicar Filtros]
    
    ClickMenu --> HideCurrentSection[Ocultar Sección Actual]
    HideCurrentSection --> ShowNewSection[Mostrar Nueva Sección]
    ShowNewSection --> UpdateBreadcrumb[Actualizar Breadcrumb]
    UpdateBreadcrumb --> WaitUser
    
    ClickTab --> SwitchTab[Cambiar Tab Activo]
    SwitchTab --> LoadTabData[Cargar Datos del Tab]
    LoadTabData --> WaitUser
    
    ClickFilter --> ApplyFilters[Aplicar Filtros]
    ApplyFilters --> RefreshData[Refrescar Datos]
    RefreshData --> WaitUser
```

### 3. Diagrama de Clases

```mermaid
classDiagram
    class NavigationManager {
        -currentSection: string
        -sections: Map<string, Section>
        -menuItems: MenuItem[]
        +init()
        +navigateToSection(sectionId: string)
        +showSection(sectionId: string)
        +hideSection(sectionId: string)
        +updateBreadcrumb(path: string[])
    }
    
    class Section {
        -id: string
        -title: string
        -element: HTMLElement
        -isVisible: boolean
        +show()
        +hide()
        +loadData()
        +applyFilters(filters: object)
    }
    
    class MenuItem {
        -id: string
        -label: string
        -icon: string
        -targetSection: string
        -isActive: boolean
        +activate()
        +deactivate()
        +onClick()
    }
    
    class DashboardController {
        -navigationManager: NavigationManager
        -dataLoader: DataLoader
        -filterManager: FilterManager
        +init()
        +refreshData()
        +applyGlobalFilters()
    }
    
    class DataLoader {
        +loadStats()
        +loadTasks(filters: object)
        +loadExtractedData(filters: object)
        +loadChartData()
    }
    
    NavigationManager --> Section
    NavigationManager --> MenuItem
    DashboardController --> NavigationManager
    DashboardController --> DataLoader
    Section --> DataLoader
```

### 4. Diagrama de Secuencia

```mermaid
sequenceDiagram
    participant U as Usuario
    participant M as Menú
    participant N as NavigationManager
    participant S as Section
    participant D as DataLoader
    
    U->>M: Click en item del menú
    M->>N: navigateToSection(sectionId)
    N->>S: hide() [sección actual]
    S-->>N: sección oculta
    N->>S: show() [nueva sección]
    S->>D: loadData() [si es necesario]
    D-->>S: datos cargados
    S-->>N: sección mostrada
    N->>M: updateActiveItem()
    M-->>U: navegación completada
    
    Note over U,D: Flujo de navegación entre secciones
    
    U->>M: Aplicar filtros
    M->>N: applyFilters(filters)
    N->>S: applyFilters(filters) [sección activa]
    S->>D: loadData(filters)
    D-->>S: datos filtrados
    S-->>U: vista actualizada
```

### 5. Diagrama de Componentes

```mermaid
graph TB
    subgraph "Dashboard Application"
        subgraph "Navigation Layer"
            SideMenu[Menú Lateral]
            Breadcrumb[Breadcrumb]
            QuickNav[Navegación Rápida]
        end
        
        subgraph "Content Layer"
            StatsSection[Sección Estadísticas]
            ChartsSection[Sección Gráficos]
            FiltersSection[Sección Filtros]
            TasksSection[Sección Tareas]
            DataSection[Sección Datos]
            ExportSection[Sección Exportación]
        end
        
        subgraph "Data Layer"
            APIClient[Cliente API]
            DataCache[Cache de Datos]
            FilterEngine[Motor de Filtros]
        end
        
        subgraph "UI Components"
            Modal[Modales]
            Tables[Tablas]
            Charts[Gráficos]
            Forms[Formularios]
        end
    end
    
    SideMenu --> StatsSection
    SideMenu --> ChartsSection
    SideMenu --> TasksSection
    SideMenu --> DataSection
    SideMenu --> ExportSection
    
    Breadcrumb --> SideMenu
    QuickNav --> SideMenu
    
    StatsSection --> APIClient
    ChartsSection --> APIClient
    TasksSection --> APIClient
    DataSection --> APIClient
    
    APIClient --> DataCache
    FiltersSection --> FilterEngine
    FilterEngine --> APIClient
    
    TasksSection --> Modal
    TasksSection --> Tables
    DataSection --> Tables
    ChartsSection --> Charts
    TasksSection --> Forms
```

## Especificaciones Técnicas

### Funcionalidades del Menú

1. **Menú Lateral Colapsible**
   - Navegación principal entre secciones
   - Iconos descriptivos para cada sección
   - Estado activo visual
   - Capacidad de colapsar/expandir

2. **Breadcrumb Navigation**
   - Muestra la ruta actual
   - Permite navegación rápida a secciones padre
   - Actualización automática

3. **Navegación por Teclado**
   - Atajos de teclado para secciones principales
   - Navegación accesible

4. **Transiciones Suaves**
   - Animaciones CSS para cambios de sección
   - Indicadores de carga
   - Feedback visual inmediato

### Estructura de Secciones

- **Dashboard Overview** (Estadísticas + Gráficos)
- **Task Management** (Gestión de Tareas)
- **Data Explorer** (Datos Extraídos)
- **Analytics** (Análisis y Reportes)
- **Export Tools** (Herramientas de Exportación)
- **Settings** (Configuración)

### Tecnologías Utilizadas

- **Frontend:** HTML5, CSS3, JavaScript ES6+
- **Framework CSS:** Bootstrap 5.3.2
- **Iconos:** Bootstrap Icons
- **Animaciones:** CSS Transitions + JavaScript
- **Gestión de Estado:** JavaScript Vanilla con patrón Observer