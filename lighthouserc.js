# Lighthouse CI Configuration
ci:
  collect:
    # Static site configuration
    staticDistDir: ./apps/web/out
    url:
      - http://localhost:3000
      - http://localhost:3000/auth/login
      - http://localhost:3000/dashboard
      - http://localhost:3000/decks/new
    
    # Server configuration for dynamic testing
    startServerCommand: npm run start
    startServerReadyPattern: ready
    startServerReadyTimeout: 60000
    
    # Collection settings
    numberOfRuns: 3
    settings:
      chromeFlags: --no-sandbox
      preset: desktop
      throttling:
        rttMs: 40
        throughputKbps: 10240
        cpuSlowdownMultiplier: 1

  assert:
    # Performance assertions
    assertions:
      "categories:performance": ["error", {"minScore": 0.8}]
      "categories:accessibility": ["error", {"minScore": 0.9}]
      "categories:best-practices": ["error", {"minScore": 0.8}]
      "categories:seo": ["error", {"minScore": 0.8}]
      
      # Specific metric assertions
      "first-contentful-paint": ["error", {"maxNumericValue": 2000}]
      "largest-contentful-paint": ["error", {"maxNumericValue": 3000}]
      "cumulative-layout-shift": ["error", {"maxNumericValue": 0.1}]
      "total-blocking-time": ["error", {"maxNumericValue": 300}]

  upload:
    target: temporary-public-storage
    
  server:
    port: 9001
    storage:
      storageMethod: sql
      sqlDialect: sqlite
      sqlDatabasePath: ./lhci.db