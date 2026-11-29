import { fireEvent, screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import FarmerListingsPage from '@/app/farmer/listings/page';
import { FARMER } from '../utils/auth-state';
import { listing, ok, okList } from '../utils/fixtures';
import { pa, renderWithLocale } from '../utils/render';
import * as listingsApi from '@/lib/api/listings';

vi.mock('@/lib/api/listings', () => ({
  listListings: vi.fn(() => okList([listing])),
  deleteListing: vi.fn(() => ok({ deleted: true })),
}));

vi.mock('@/lib/api/bids', () => ({
  listFarmerBids: vi.fn(() => okList([])),
  acceptBid: vi.fn(),
  rejectBid: vi.fn(),
  counterBid: vi.fn(),
}));

describe('Farmer listings page with delete & filter controls', () => {
  it('renders translated status filter tabs and delete button in Punjabi', async () => {
    renderWithLocale(<FarmerListingsPage />, { user: FARMER });

    // Verify filter tabs are rendered
    expect(await screen.findByText(pa('listing.tabAll'))).toBeInTheDocument();
    expect(screen.getByText(pa('listing.tabActive'))).toBeInTheDocument();
    expect(screen.getByText(pa('listing.tabSoldOut'))).toBeInTheDocument();
    expect(screen.getByText(pa('listing.tabDrafts'))).toBeInTheDocument();

    // Verify edit link and delete button
    expect(screen.getByText(pa('common.edit'))).toBeInTheDocument();
    expect(screen.getByText(pa('listing.delete'))).toBeInTheDocument();
  });

  it('opens confirmation modal and deletes listing when confirmed', async () => {
    renderWithLocale(<FarmerListingsPage />, { user: FARMER });

    const deleteBtn = await screen.findByText(pa('listing.delete'));
    fireEvent.click(deleteBtn);

    // Modal should appear with translated confirmation copy
    expect(screen.getByText(pa('listing.deleteConfirmTitle'))).toBeInTheDocument();
    expect(screen.getByText(pa('order.actions.cancel'))).toBeInTheDocument();

    // Confirm deletion
    const confirmBtn = screen.getByText(pa('listing.deleteConfirmButton'));
    fireEvent.click(confirmBtn);

    expect(listingsApi.deleteListing).toHaveBeenCalledWith(listing.id);
  });
});
