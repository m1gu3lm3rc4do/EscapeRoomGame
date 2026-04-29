# Game — Escape Room 3D

Cliente de juego en **pygame + OpenGL**. Renderiza una sala 3D con antorchas animadas y muestra las preguntas directamente en pantalla. Se puede lanzar desde el dashboard Streamlit o de forma independiente.

## Stack

| Librería      | Versión  | Uso                              |
|---------------|----------|----------------------------------|
| pygame        | 2.5.2    | Ventana, eventos, fuentes, HUD   |
| PyOpenGL      | 3.1.7    | Renderizado 3D de la sala        |
| Requests      | 2.31.0   | Login y envío de sesión a la API |

## Requisitos

- Python **3.12** (pygame 2.5.2 no tiene wheel para Python 3.14)
- Backend Django corriendo en `http://localhost:8000`

## Instalación

```bash
pip install -r requirements.txt
```

## Ejecutar

### Desde Streamlit (recomendado)
Haz clic en **▶ Iniciar Juego** en el tab "Jugar" del dashboard.
El token de sesión se pasa automáticamente.

### Manual (consola)
```bash
python main.py <token> <usuario> <dificultad>

# Ejemplo
python main.py eyJhbGci... miguel medium
```

Si se ejecuta sin argumentos, pedirá usuario y contraseña en la terminal.

## Controles

| Tecla     | Acción                  |
|-----------|-------------------------|
| `1`       | Seleccionar opción 1    |
| `2`       | Seleccionar opción 2    |
| `3`       | Seleccionar opción 3    |
| `4`       | Seleccionar opción 4    |
| `ESC`     | Salir del juego         |

## Variables de entorno

| Variable  | Default                 | Descripción           |
|-----------|-------------------------|-----------------------|
| `API_URL` | `http://localhost:8000` | URL base del backend  |

## Estructura

```
game/
├── main.py           # Bucle principal, render 3D y HUD
├── api_client.py     # Cliente HTTP para login y sesiones
├── requirements.txt  # Dependencias
└── README.md
```
