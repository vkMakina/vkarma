import { test, expect } from '@playwright/test'

test.describe('Dashboard Usage Tracking', () => {
  test.beforeEach(async ({ page }) => {
    // Mock authentication and navigate to dashboard
    await page.goto('/dashboard')
    
    // Mock API responses
    await page.route('**/api/usage/summary', async route => {
      await route.fulfill({
        json: {
          plan: 'free',
          usage: {
            slides_created: { current: 75, limit: 100, percentage: 75 },
            exports_generated: { current: 15, limit: 20, percentage: 75 },
            storage_used: { current: 314572800, limit: 524288000, percentage: 60 }
          },
          generated_at: '2023-01-01T00:00:00Z'
        }
      })
    })
    
    await page.route('**/api/usage/analytics', async route => {
      await route.fulfill({
        json: {
          analytics: {
            total_usage_percentage: 70,
            near_limits: [
              { type: 'slides_created', percentage: 75 }
            ],
            recommendations: [
              { type: 'upgrade_plan', message: 'Consider upgrading your plan' }
            ]
          }
        }
      })
    })
  })

  test('should display usage overview', async ({ page }) => {
    await expect(page.getByText('Usage Overview')).toBeVisible()
    await expect(page.getByText('75 / 100')).toBeVisible()
    await expect(page.getByText('15 / 20')).toBeVisible()
  })

  test('should show progress bars', async ({ page }) => {
    const progressBars = page.locator('[role="progressbar"]')
    await expect(progressBars).toHaveCount(3)
    
    // Check that progress bars are visible and have correct values
    await expect(progressBars.first()).toHaveAttribute('aria-valuenow', '75')
  })

  test('should display usage warnings', async ({ page }) => {
    await expect(page.getByText(/approaching limit/i)).toBeVisible()
  })

  test('should show upgrade recommendations', async ({ page }) => {
    await expect(page.getByText(/upgrade your plan/i)).toBeVisible()
    await expect(page.getByRole('button', { name: 'Upgrade Plan' })).toBeVisible()
  })

  test('should update usage in real-time', async ({ page }) => {
    // Initial state
    await expect(page.getByText('75 / 100')).toBeVisible()
    
    // Mock updated usage
    await page.route('**/api/usage/summary', async route => {
      await route.fulfill({
        json: {
          plan: 'free',
          usage: {
            slides_created: { current: 76, limit: 100, percentage: 76 },
            exports_generated: { current: 15, limit: 20, percentage: 75 },
            storage_used: { current: 314572800, limit: 524288000, percentage: 60 }
          },
          generated_at: '2023-01-01T00:00:00Z'
        }
      })
    })
    
    // Trigger refresh (simulate user action that would update usage)
    await page.getByRole('button', { name: 'Refresh' }).click()
    
    // Check updated value
    await expect(page.getByText('76 / 100')).toBeVisible()
  })
})

test.describe('Deck Creation Flow', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/dashboard')
    
    // Mock quota check
    await page.route('**/api/usage/quota/**', async route => {
      await route.fulfill({
        json: { allowed: true, current_usage: 45, limit: 100 }
      })
    })
  })

  test('should create new presentation deck', async ({ page }) => {
    await page.getByRole('button', { name: 'Create New Deck' }).click()
    
    await expect(page.getByRole('dialog')).toBeVisible()
    await expect(page.getByText('Create New Presentation')).toBeVisible()
    
    await page.getByPlaceholder('Presentation title').fill('Test Presentation')
    await page.getByPlaceholder('Description').fill('Test description')
    
    await page.getByRole('button', { name: 'Create' }).click()
    
    await expect(page).toHaveURL(/\/decks\/.*/)
    await expect(page.getByText('Test Presentation')).toBeVisible()
  })

  test('should handle quota exceeded', async ({ page }) => {
    // Mock quota exceeded
    await page.route('**/api/usage/quota/**', async route => {
      await route.fulfill({
        json: { allowed: false, current_usage: 100, limit: 100 }
      })
    })
    
    await page.getByRole('button', { name: 'Create New Deck' }).click()
    
    await expect(page.getByText(/quota exceeded/i)).toBeVisible()
    await expect(page.getByText(/upgrade your plan/i)).toBeVisible()
  })
})

test.describe('Responsive Design', () => {
  test('should work on mobile devices', async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 667 })
    await page.goto('/dashboard')
    
    // Check mobile navigation
    await expect(page.getByRole('button', { name: 'Menu' })).toBeVisible()
    
    // Open mobile menu
    await page.getByRole('button', { name: 'Menu' }).click()
    await expect(page.getByText('Dashboard')).toBeVisible()
    await expect(page.getByText('Presentations')).toBeVisible()
  })

  test('should work on tablet devices', async ({ page }) => {
    await page.setViewportSize({ width: 768, height: 1024 })
    await page.goto('/dashboard')
    
    // Check that layout adapts to tablet size
    await expect(page.getByText('Usage Overview')).toBeVisible()
    await expect(page.getByRole('button', { name: 'Create New Deck' })).toBeVisible()
  })
})