/**
 * @jest-environment jsdom
 */
import { render, screen, waitFor } from '@testing-library/react'
import { UsageTrackingDashboard } from '../dashboard/usage-tracking'

// Mock the usage tracking service
const mockUsageData = {
  plan: 'free',
  usage: {
    slides_created: {
      current: 85,
      limit: 100,
      percentage: 85,
      unlimited: false
    },
    exports_generated: {
      current: 18,
      limit: 20,
      percentage: 90,
      unlimited: false
    },
    storage_used: {
      current: 314572800, // 300MB
      limit: 524288000, // 500MB
      percentage: 60,
      unlimited: false
    }
  },
  generated_at: '2023-01-01T00:00:00Z'
}

// Mock fetch
global.fetch = jest.fn()

describe('UsageTrackingDashboard', () => {
  beforeEach(() => {
    jest.clearAllMocks()
    ;(fetch as jest.MockedFunction<typeof fetch>).mockResolvedValue({
      ok: true,
      json: async () => mockUsageData,
    } as Response)
  })

  it('renders usage summary correctly', async () => {
    render(<UsageTrackingDashboard />)
    
    await waitFor(() => {
      expect(screen.getByText('Usage Overview')).toBeInTheDocument()
      expect(screen.getByText('85 / 100')).toBeInTheDocument()
      expect(screen.getByText('18 / 20')).toBeInTheDocument()
    })
  })

  it('shows warning for high usage', async () => {
    render(<UsageTrackingDashboard />)
    
    await waitFor(() => {
      // Should show warning for exports (90% usage)
      expect(screen.getByText(/approaching limit/i)).toBeInTheDocument()
    })
  })

  it('displays progress bars with correct percentages', async () => {
    render(<UsageTrackingDashboard />)
    
    await waitFor(() => {
      const progressBars = screen.getAllByRole('progressbar')
      expect(progressBars).toHaveLength(3) // slides, exports, storage
      
      // Check that progress bars have correct aria-valuenow attributes
      expect(progressBars[0]).toHaveAttribute('aria-valuenow', '85')
      expect(progressBars[1]).toHaveAttribute('aria-valuenow', '90')
      expect(progressBars[2]).toHaveAttribute('aria-valuenow', '60')
    })
  })

  it('shows upgrade recommendation for high usage', async () => {
    render(<UsageTrackingDashboard />)
    
    await waitFor(() => {
      expect(screen.getByText(/upgrade your plan/i)).toBeInTheDocument()
    })
  })

  it('handles loading state', () => {
    ;(fetch as jest.MockedFunction<typeof fetch>).mockImplementation(
      () => new Promise(resolve => setTimeout(resolve, 1000))
    )
    
    render(<UsageTrackingDashboard />)
    
    expect(screen.getByText(/loading/i)).toBeInTheDocument()
  })

  it('handles error state', async () => {
    ;(fetch as jest.MockedFunction<typeof fetch>).mockRejectedValue(
      new Error('Failed to fetch')
    )
    
    render(<UsageTrackingDashboard />)
    
    await waitFor(() => {
      expect(screen.getByText(/error loading/i)).toBeInTheDocument()
    })
  })
})