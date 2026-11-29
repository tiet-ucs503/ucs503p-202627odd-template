'use client';

import Link from 'next/link';
import { useEffect, useMemo, useState } from 'react';
import { RequireAuth } from '@/features/auth/guards';
import { ListingCard } from '@/components/listing-card';
import { ConfirmDeleteModal } from '@/components/confirm-delete-modal';
import { Button, EmptyState, Spinner, Alert } from '@/components/ui';
import { useLocale } from '@/features/i18n/locale-context';
import { deleteListing, listListings } from '@/lib/api/listings';
import { getErrorMessage } from '@/lib/api/errors';
import { FarmerBidsList } from '@/features/bids/FarmerBidsList';
import type { Listing } from '@/lib/api/types';

type FilterTab = 'all' | 'active' | 'sold_out' | 'draft';

function FarmerListings() {
  const { t } = useLocale();
  const [listings, setListings] = useState<Listing[] | null>(null);
  const [error, setError] = useState('');
  const [activeTab, setActiveTab] = useState<FilterTab>('all');
  const [targetDelete, setTargetDelete] = useState<Listing | null>(null);
  const [isDeleting, setIsDeleting] = useState(false);
  const [deleteError, setDeleteError] = useState('');
  const [successNotice, setSuccessNotice] = useState('');

  useEffect(() => {
    void listListings({ mine: true, limit: 50 })
      .then((result) => setListings(result.data))
      .catch((cause) => setError(getErrorMessage(cause)));
  }, []);

  const counts = useMemo(() => {
    if (!listings) return { all: 0, active: 0, sold_out: 0, draft: 0 };
    return {
      all: listings.length,
      active: listings.filter((l) => l.status === 'active').length,
      sold_out: listings.filter((l) => l.status === 'sold_out').length,
      draft: listings.filter((l) => l.status === 'draft').length,
    };
  }, [listings]);

  const filteredListings = useMemo(() => {
    if (!listings) return [];
    if (activeTab === 'all') return listings;
    return listings.filter((l) => l.status === activeTab);
  }, [listings, activeTab]);

  async function handleDeleteConfirm() {
    if (!targetDelete) return;
    setIsDeleting(true);
    setDeleteError('');
    try {
      await deleteListing(targetDelete.id);
      setListings((prev) => (prev ? prev.filter((l) => l.id !== targetDelete.id) : []));
      setSuccessNotice(t('listing.deleteSuccess'));
      setTargetDelete(null);
    } catch (cause) {
      setDeleteError(getErrorMessage(cause, t('listing.form.fail')));
    } finally {
      setIsDeleting(false);
    }
  }

  if (error && !listings) return <Alert>{error}</Alert>;
  if (!listings) return <Spinner />;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-4xl text-forest">{t('listing.minTitle')}</h1>
        </div>
        <Link href="/farmer/listings/new">
          <Button>{t('dashboard.addProduce')}</Button>
        </Link>
      </div>

      {successNotice ? (
        <Alert tone="good">
          {successNotice}
        </Alert>
      ) : null}

      {/* Status Filter Tabs */}
      <div className="flex flex-wrap gap-2 border-b border-forest/10 pb-3">
        {(
          [
            { id: 'all', label: t('listing.tabAll'), count: counts.all },
            { id: 'active', label: t('listing.tabActive'), count: counts.active },
            { id: 'sold_out', label: t('listing.tabSoldOut'), count: counts.sold_out },
            { id: 'draft', label: t('listing.tabDrafts'), count: counts.draft },
          ] as const
        ).map((tab) => {
          const isSelected = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              type="button"
              onClick={() => setActiveTab(tab.id)}
              className={`inline-flex items-center gap-2 rounded-xl px-3.5 py-2 text-sm font-bold transition cursor-pointer ${
                isSelected
                  ? 'bg-forest text-paper shadow-xs'
                  : 'bg-sand/30 text-ink/75 hover:bg-sand/50 hover:text-forest'
              }`}
            >
              <span>{tab.label}</span>
              <span
                className={`rounded-full px-2 py-0.5 text-xs ${
                  isSelected ? 'bg-leaf/30 text-paper' : 'bg-forest/10 text-ink/65'
                }`}
              >
                {tab.count}
              </span>
            </button>
          );
        })}
      </div>

      {filteredListings.length === 0 ? (
        <EmptyState title={t('listing.minEmptyTitle')} body={t('listing.minEmptyBody')} />
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {filteredListings.map((listing) => (
            <div key={listing.id} className="flex flex-col justify-between space-y-3 rounded-2xl border border-forest/10 bg-field/30 p-2.5">
              <ListingCard listing={listing} />
              <div className="flex items-center gap-2 pt-1">
                <Link
                  href={`/farmer/listings/${listing.id}/edit`}
                  className="inline-flex flex-1 items-center justify-center rounded-xl bg-forest/8 px-3 py-2 text-xs font-bold text-forest transition hover:bg-forest/15"
                >
                  {t('common.edit')}
                </Link>
                <button
                  type="button"
                  onClick={() => {
                    setDeleteError('');
                    setTargetDelete(listing);
                  }}
                  className="inline-flex items-center justify-center gap-1 rounded-xl border border-rose-200 bg-rose-50/50 px-3 py-2 text-xs font-bold text-rose-700 transition hover:bg-rose-100 hover:border-rose-300 cursor-pointer"
                  aria-label={`${t('listing.delete')} ${listing.crop}`}
                >
                  <svg
                    className="h-3.5 w-3.5"
                    fill="none"
                    viewBox="0 0 24 24"
                    strokeWidth="2"
                    stroke="currentColor"
                    aria-hidden="true"
                  >
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      d="M14.74 9l-.346 9m-4.788 0L9.26 9m9.968-3.21c.342.052.682.107 1.022.166m-1.022-.165L18.16 19.673a2.25 2.25 0 01-2.244 2.077H8.084a2.25 2.25 0 01-2.244-2.077L4.772 5.79m14.456 0a48.108 48.108 0 00-3.478-.397m-12 .562c.34-.059.68-.114 1.022-.165m0 0a48.11 48.11 0 013.478-.397m7.5 0v-.916c0-1.18-.91-2.164-2.09-2.201a51.964 51.964 0 00-3.32 0c-1.18.037-2.09 1.022-2.09 2.201v.916m7.5 0a48.667 48.667 0 00-7.5 0"
                    />
                  </svg>
                  <span>{t('listing.delete')}</span>
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      <div className="border-t border-forest/10 pt-8 space-y-4">
        <FarmerBidsList />
      </div>

      <ConfirmDeleteModal
        isOpen={Boolean(targetDelete)}
        crop={targetDelete?.crop ?? ''}
        isDeleting={isDeleting}
        error={deleteError}
        onClose={() => {
          if (!isDeleting) setTargetDelete(null);
        }}
        onConfirm={handleDeleteConfirm}
      />
    </div>
  );
}

export default function FarmerListingsPage() {
  return (
    <RequireAuth roles={['FARMER']}>
      <FarmerListings />
    </RequireAuth>
  );
}
