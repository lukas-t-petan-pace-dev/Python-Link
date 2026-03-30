/**
 * PyLink Runtime - JavaScript runtime for PyLink framework
 * 
 * Loads Python components via <link rel="pylink"> tags and executes them
 * using Pyodide (Python in WebAssembly).
 * 
 * Version: 0.1.0
 * License: MIT
 */

(function(global) {
    'use strict';

    const PyLinkRuntime = {
        pyodide: null,
        loadedModules: new Map(),
        components: new Map(),
        config: {
            pyodideUrl: 'https://cdn.jsdelivr.net/pyodide/v0.24.1/full/',
            maxRetries: 3,
            retryDelay: 1000,
            debug: false
        },

        async init(options = {}) {
            this.config = { ...this.config, ...options };
            this.log('Initializing PyLink Runtime...');
            
            await this.loadPyodide();
            await this.scanAndLoadComponents();
            this.setupMutationObserver();
            
            this.log('PyLink Runtime initialized successfully!');
        },

        async loadPyodide() {
            if (this.pyodide) return;

            this.log('Loading Pyodide...');

            const script = document.createElement('script');
            script.src = `${this.config.pyodideUrl}pyodide.js`;
            document.head.appendChild(script);

            await new Promise((resolve, reject) => {
                script.onload = resolve;
                script.onerror = reject;
            });

            this.pyodide = await window.loadPyodide({
                indexURL: this.config.pyodideUrl
            });

            await this.pyodide.loadPackage(['micropip']);
            
            this.log('Pyodide loaded successfully!');
        },

        async scanAndLoadComponents() {
            const links = document.querySelectorAll('link[rel="pylink"]');
            this.log(`Found ${links.length} component(s) to load`);

            for (const link of links) {
                await this.loadComponent(link);
            }
        },

        async loadComponent(link) {
            const href = link.getAttribute('href');
            const type = link.getAttribute('type') || 'text/python';
            
            if (!href) {
                console.warn('PyLink: <link> without href attribute');
                return;
            }

            if (this.loadedModules.has(href)) {
                this.log(`Module ${href} already loaded`);
                return;
            }

            this.log(`Loading component: ${href}`);

            try {
                const response = await fetch(href);
                if (!response.ok) {
                    throw new Error(`Failed to fetch ${href}: ${response.status}`);
                }
                
                const code = await response.text();
                
                await this.executePythonCode(code, href);
                this.loadedModules.set(href, true);
                
                this.log(`Component loaded: ${href}`);
                
            } catch (error) {
                console.error(`PyLink: Error loading component ${href}:`, error);
            }
        },

        async executePythonCode(code, modulePath) {
            const moduleName = this.getModuleName(modulePath);
            
            try {
                await this.pyodide.runPythonAsync(`
import sys
import json

# PyLink builtins
class PyLinkComponent:
    pass

def render_component(component_class, props=None, children=None):
    """Render a PyComponent to HTML"""
    if props is None:
        props = {}
    if children is None:
        children = []
    
    try:
        instance = component_class(**props)
        return instance.render()
    except Exception as e:
        return f"<div class='pylink-error'>Error: {str(e)}</div>"

def create_state(initial_value):
    """Create reactive state"""
    return {"value": initial_value, "listeners": []}

# Set up module
sys.modules["${moduleName}"] = type(sys)("${moduleName}")
                `);

                await this.pyodide.runPythonAsync(code);

                const registerCode = `
try:
    import ${moduleName.replace('-', '_')}
    
    # Find and register component classes
    for name in dir(${moduleName.replace('-', '_')}):
        obj = getattr(${moduleName.replace('-', '_')}, name)
        if isinstance(obj, type) and issubclass(obj, PyComponent) and obj != PyComponent:
            _pylink_register_component("${moduleName}", name)
            print(f"Registered component: {name}")
except Exception as e:
    print(f"Error registering components: {e}")
                `;
                
                await this.pyodide.runPythonAsync(registerCode);

            } catch (error) {
                console.error(`PyLink: Error executing Python code:`, error);
                throw error;
            }
        },

        getModuleName(path) {
            const filename = path.split('/').pop().replace('.py', '');
            return filename.replace(/[^a-zA-Z0-9_]/g, '_');
        },

        setupMutationObserver() {
            const observer = new MutationObserver((mutations) => {
                for (const mutation of mutations) {
                    for (const node of mutation.addedNodes) {
                        if (node.nodeType === Node.ELEMENT_NODE) {
                            this.handleNewElement(node);
                        }
                    }
                    
                    if (mutation.type === 'attributes' && 
                        mutation.attributeName === 'href') {
                        this.scanAndLoadComponents();
                    }
                }
            });

            observer.observe(document.body, {
                childList: true,
                subtree: true,
                attributes: true,
                attributeFilter: ['rel', 'href']
            });
        },

        handleNewElement(element) {
            const links = element.querySelectorAll?.('link[rel="pylink"]') || [];
            if (element.matches?.('link[rel="pylink"]')) {
                links.push(element);
            }
            
            for (const link of links) {
                this.loadComponent(link);
            }

            this.renderComponents();
        },

        async renderComponents() {
            const unregisteredComponents = document.querySelectorAll('[data-pylink-component]:not([data-pylink-rendered])');
            
            for (const el of unregisteredComponents) {
                const componentName = el.getAttribute('data-pylink-component');
                const props = this.parseProps(el);
                const children = el.innerHTML;
                
                await this.renderComponentToElement(el, componentName, props, children);
            }
        },

        parseProps(element) {
            const props = {};
            const attrs = element.attributes;
            
            for (const attr of attrs) {
                if (!attr.name.startsWith('data-') && 
                    !['class', 'id', 'style'].includes(attr.name)) {
                    props[attr.name] = attr.value;
                }
            }
            
            return props;
        },

        async renderComponentToElement(element, componentName, props, children) {
            try {
                const propsJson = JSON.stringify(props).replace(/"/g, "'");
                
                const renderCode = `
import json

props_dict = json.loads('${propsJson}'.replace("'", '"'))

component = ${componentName}(**props_dict)
html = component.render()

# Store component instance for later updates
_pylink_component_instances["${componentName}_${element.id || Math.random().toString(36).substr(2, 9)}"] = component
html
                `;
                
                const html = await this.pyodide.runPythonAsync(renderCode);
                
                element.innerHTML = html;
                element.setAttribute('data-pylink-rendered', 'true');
                
                this.attachEventHandlers(element, componentName);
                
            } catch (error) {
                console.error(`PyLink: Error rendering component:`, error);
                element.innerHTML = `<div class="pylink-error">Error: ${error.message}</div>`;
            }
        },

        attachEventHandlers(element, componentName) {
            const eventElements = element.querySelectorAll('[data-event]');
            
            for (const el of eventElements) {
                const eventType = el.getAttribute('data-event-type');
                const handler = el.getAttribute('data-event-handler');
                
                if (eventType && handler) {
                    el.addEventListener(eventType, async (event) => {
                        await this.callPythonHandler(componentName, handler, event);
                    });
                }
            }
        },

        async callPythonHandler(componentName, methodName, event) {
            try {
                const handlerCode = `
instance = _pylink_component_instances.get("${componentName}", None)
if instance and hasattr(instance, "${methodName}"):
    result = getattr(instance, "${methodName}")()
    # Trigger re-render if needed
    print("Handler executed")
else:
                    print("Handler not found")
                `;
                
                await this.pyodide.runPythonAsync(handlerCode);
                
            } catch (error) {
                console.error(`PyLink: Error calling handler:`, error);
            }
        },

        async callComponentMethod(componentName, methodName, ...args) {
            try {
                const argsJson = JSON.stringify(args).replace(/"/g, "'");
                
                const code = `
instance = _pylink_component_instances.get("${componentName}", None)
if instance and hasattr(instance, "${methodName}"):
    getattr(instance, "${methodName}")(${argsJson.replace(/"/g, "'")})
                `;
                
                await this.pyodide.runPythonAsync(code);
                
            } catch (error) {
                console.error(`PyLink: Error calling method:`, error);
            }
        },

        async updateComponent(elementId, props = {}) {
            const element = document.getElementById(elementId);
            if (!element) return;
            
            const componentName = element.getAttribute('data-pylink-component');
            if (!componentName) return;
            
            await this.renderComponentToElement(element, componentName, props, element.innerHTML);
        },

        log(message) {
            if (this.config.debug) {
                console.log(`[PyLink] ${message}`);
            }
        },

        exposeToPython() {
            if (!this.pyodide) return;
            
            this.pyodide.runPython(`
# Expose JavaScript functions to Python
import js
from pyscript import window

_pylink_component_instances = {}

def _pylink_register_component(module_name, class_name):
    """Register a component class"""
    global _pylink_components
    if '_pylink_components' not in globals():
        _pylink_components = {}
    _pylink_components[class_name] = (module_name, class_name)

def _pylink_get_element(selector):
    """Get DOM element by selector"""
    return js.document.querySelector(selector)

def _pylink_set_html(selector, html):
    """Set HTML content of element"""
    el = js.document.querySelector(selector)
    if el:
        el.innerHTML = html

def _pylink_get_attr(selector, attr):
    """Get element attribute"""
    el = js.document.querySelector(selector)
    return el.getAttribute(attr) if el else None

def _pylink_set_attr(selector, attr, value):
    """Set element attribute"""
    el = js.document.querySelector(selector)
    if el:
        el.setAttribute(attr, value)

def _pylink_add_event(selector, event_type, handler_name):
    """Add event listener"""
    el = js.document.querySelector(selector)
    if el:
        def wrapper(event):
            instance = _pylink_component_instances.get(handler_name.split('.')[0], None)
            if instance and hasattr(instance, handler_name):
                getattr(instance, handler_name)(event)
        el.addEventListener(event_type, wrapper)

# Print ready message
print("PyLink runtime ready!")
            `);
        }
    };

    global.PyLink = PyLinkRuntime;
    
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', () => {
            PyLinkRuntime.init();
        });
    } else {
        PyLinkRuntime.init();
    }

})(typeof window !== 'undefined' ? window : this);
