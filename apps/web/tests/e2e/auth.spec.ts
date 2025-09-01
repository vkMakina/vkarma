import { test, expect } from '@playwright/test'

test.describe('Authentication Flow', () => {
  test.beforeEach(async ({ page }) => {
    // Go to the authentication page
    await page.goto('/auth/login')
  })

  test('should display login form', async ({ page }) => {
    await expect(page.getByRole('heading', { name: 'Sign In' })).toBeVisible()
    await expect(page.getByPlaceholder('Email')).toBeVisible()
    await expect(page.getByPlaceholder('Password')).toBeVisible()
    await expect(page.getByRole('button', { name: 'Sign In' })).toBeVisible()
  })

  test('should show validation errors for empty form', async ({ page }) => {
    await page.getByRole('button', { name: 'Sign In' }).click()
    
    await expect(page.getByText('Email is required')).toBeVisible()
    await expect(page.getByText('Password is required')).toBeVisible()
  })

  test('should navigate to register page', async ({ page }) => {
    await page.getByText('Don\'t have an account?').click()
    await page.getByRole('link', { name: 'Sign up' }).click()
    
    await expect(page).toHaveURL('/auth/register')
    await expect(page.getByRole('heading', { name: 'Create Account' })).toBeVisible()
  })

  test('should handle invalid login credentials', async ({ page }) => {
    await page.getByPlaceholder('Email').fill('invalid@example.com')
    await page.getByPlaceholder('Password').fill('wrongpassword')
    await page.getByRole('button', { name: 'Sign In' }).click()
    
    await expect(page.getByText('Invalid credentials')).toBeVisible()
  })

  test('should display OAuth options', async ({ page }) => {
    await expect(page.getByRole('button', { name: 'Continue with Google' })).toBeVisible()
    await expect(page.getByRole('button', { name: 'Continue with Microsoft' })).toBeVisible()
  })
})

test.describe('Registration Flow', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/auth/register')
  })

  test('should display registration form', async ({ page }) => {
    await expect(page.getByRole('heading', { name: 'Create Account' })).toBeVisible()
    await expect(page.getByPlaceholder('Full Name')).toBeVisible()
    await expect(page.getByPlaceholder('Email')).toBeVisible()
    await expect(page.getByPlaceholder('Password')).toBeVisible()
    await expect(page.getByPlaceholder('Organization Name')).toBeVisible()
    await expect(page.getByRole('button', { name: 'Create Account' })).toBeVisible()
  })

  test('should validate form fields', async ({ page }) => {
    await page.getByRole('button', { name: 'Create Account' }).click()
    
    await expect(page.getByText('Name is required')).toBeVisible()
    await expect(page.getByText('Email is required')).toBeVisible()
    await expect(page.getByText('Password is required')).toBeVisible()
    await expect(page.getByText('Organization name is required')).toBeVisible()
  })

  test('should validate email format', async ({ page }) => {
    await page.getByPlaceholder('Email').fill('invalid-email')
    await page.getByRole('button', { name: 'Create Account' }).click()
    
    await expect(page.getByText('Please enter a valid email')).toBeVisible()
  })

  test('should validate password strength', async ({ page }) => {
    await page.getByPlaceholder('Password').fill('weak')
    await page.getByRole('button', { name: 'Create Account' }).click()
    
    await expect(page.getByText('Password must be at least 8 characters')).toBeVisible()
  })
})

test.describe('Authenticated User Flow', () => {
  test.beforeEach(async ({ page }) => {
    // Mock successful authentication
    await page.goto('/auth/login')
    await page.getByPlaceholder('Email').fill('test@example.com')
    await page.getByPlaceholder('Password').fill('testpassword123')
    await page.getByRole('button', { name: 'Sign In' }).click()
    
    // Should redirect to dashboard
    await expect(page).toHaveURL('/dashboard')
  })

  test('should display dashboard after login', async ({ page }) => {
    await expect(page.getByRole('heading', { name: 'Dashboard' })).toBeVisible()
    await expect(page.getByText('Welcome back')).toBeVisible()
  })

  test('should display user menu', async ({ page }) => {
    await page.getByRole('button', { name: 'User menu' }).click()
    
    await expect(page.getByText('Profile')).toBeVisible()
    await expect(page.getByText('Settings')).toBeVisible()
    await expect(page.getByText('Sign out')).toBeVisible()
  })

  test('should logout user', async ({ page }) => {
    await page.getByRole('button', { name: 'User menu' }).click()
    await page.getByText('Sign out').click()
    
    await expect(page).toHaveURL('/auth/login')
    await expect(page.getByRole('heading', { name: 'Sign In' })).toBeVisible()
  })
})