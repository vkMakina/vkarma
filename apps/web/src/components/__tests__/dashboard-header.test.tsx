/**
 * @jest-environment jsdom
 */
import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { useSession } from 'next-auth/react'
import { DashboardHeader } from '../dashboard-header'

// Mock next-auth
jest.mock('next-auth/react')
const mockUseSession = useSession as jest.MockedFunction<typeof useSession>

// Mock usage tracking service
jest.mock('@/services/usage-tracking', () => ({
  UsageTrackingService: jest.fn().mockImplementation(() => ({
    getUsageSummary: jest.fn().mockResolvedValue({
      plan: 'free',
      usage: {
        slides_created: { current: 45, limit: 100, percentage: 45 },
        exports_generated: { current: 12, limit: 20, percentage: 60 },
      },
    }),
  })),
}))

describe('DashboardHeader', () => {
  beforeEach(() => {
    mockUseSession.mockReturnValue({
      data: {
        user: {
          name: 'Test User',
          email: 'test@example.com',
          image: null,
        },
        expires: '2023-12-31T23:59:59.999Z',
      },
      status: 'authenticated',
    })
  })

  it('renders user name and organization info', () => {
    render(<DashboardHeader organizationName="Test Organization" />)
    
    expect(screen.getByText('Test User')).toBeInTheDocument()
    expect(screen.getByText('Test Organization')).toBeInTheDocument()
  })

  it('shows usage summary when loaded', async () => {
    render(<DashboardHeader organizationName="Test Organization" />)
    
    await waitFor(() => {
      expect(screen.getByText('45%')).toBeInTheDocument()
      expect(screen.getByText('60%')).toBeInTheDocument()
    })
  })

  it('opens user menu when avatar is clicked', async () => {
    const user = userEvent.setup()
    render(<DashboardHeader organizationName="Test Organization" />)
    
    const avatar = screen.getByRole('button', { name: /user menu/i })
    await user.click(avatar)
    
    expect(screen.getByText('Profile')).toBeInTheDocument()
    expect(screen.getByText('Settings')).toBeInTheDocument()
    expect(screen.getByText('Sign out')).toBeInTheDocument()
  })

  it('shows upgrade prompt for free plan users', async () => {
    render(<DashboardHeader organizationName="Test Organization" />)
    
    await waitFor(() => {
      expect(screen.getByText(/upgrade plan/i)).toBeInTheDocument()
    })
  })
})