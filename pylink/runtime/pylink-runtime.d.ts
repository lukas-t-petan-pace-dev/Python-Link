/**
 * PyLink Runtime TypeScript Definitions
 */

export interface PyLinkConfig {
  pyodideUrl?: string;
  maxRetries?: number;
  retryDelay?: number;
  debug?: boolean;
}

export interface PyLinkComponentProps {
  [key: string]: string | number | boolean;
}

export interface PyLinkComponent {
  name: string;
  render(props?: PyLinkComponentProps, children?: string): string;
}

export interface PyLink {
  /**
   * Initialize PyLink runtime
   */
  init(options?: PyLinkConfig): Promise<void>;

  /**
   * Load a Python component from URL
   */
  loadComponent(link: HTMLLinkElement): Promise<void>;

  /**
   * Scan and load all components from <link rel="pylink"> tags
   */
  scanAndLoadComponents(): Promise<void>;

  /**
   * Render a specific component
   */
  renderComponents(): Promise<void>;

  /**
   * Update a component with new props
   */
  updateComponent(elementId: string, props?: PyLinkComponentProps): Promise<void>;

  /**
   * Call a component method
   */
  callComponentMethod(componentName: string, methodName: string, ...args: any[]): Promise<void>;

  /**
   * Expose JavaScript functions to Python
   */
  exposeToPython(): void;

  /**
   * Current configuration
   */
  config: PyLinkConfig;

  /**
   * Loaded modules
   */
  loadedModules: Map<string, boolean>;

  /**
   * Registered components
   */
  components: Map<string, PyLinkComponent>;
}

declare global {
  interface Window {
    PyLink: PyLink;
  }
}

export {};
