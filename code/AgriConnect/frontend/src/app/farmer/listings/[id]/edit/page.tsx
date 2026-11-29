'use client';

import { useParams, useRouter } from 'next/navigation';
import { useEffect, useState } from 'react';
import { RequireAuth } from '@/features/auth/guards';
import { ListingForm } from '@/features/listings/listing-form';
import { ConfirmDeleteModal } from '@/components/confirm-delete-modal';
import { useLocale } from '@/features/i18n/locale-context';
import { Alert, Spinner } from '@/components/ui';
import { deleteListing, getListing } from '@/lib/api/listings';
import { getErrorMessage } from '@/lib/api/errors';
import type { Listing } from '@/lib/api/types';

function EditListing() {
  const params = useParams<{ id: string }>();
  const router = useRouter();
  const { t } = useLocale();
  const [listing, setListing] = useState<Listing | null>(null);
  const [error, setError] = useState('');
  const [showDeleteModal, setShowDeleteModal] = useState(false);
  const [isDeleting, setIsDeleting] = useState(false);
  const [deleteError, setDeleteError] = useState('');

  useEffect(() => {
    void getListing(params.id)
      .then((result) => setListing(result.data))
      .catch((cause) => setError(getErrorMessage(cause)));
  }, [params.id]);

  async function handleDeleteConfirm() {
    if (!listing) return;
    setIsDeleting(true);
    setDeleteError('');
    try {
      await deleteListing(listing.id);
      router.push('/farmer/listings');
    } catch (cause) {
      setDeleteError(getErrorMessage(cause, t('listing.form.fail')));
      setIsDeleting(false);
    }
  }

  if (error) return <Alert>{error}</Alert>;
  if (!listing) return <Spinner />;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <h1 className="font-display text-4xl text-forest">
          {t('listing.editTitle', { crop: listing.crop })}
        </h1>
        <button
          type="button"
          onClick={() => {
            setDeleteError('');
            setShowDeleteModal(true);
          }}
          className="inline-flex items-center gap-1.5 rounded-xl border border-rose-300 bg-rose-50 px-3.5 py-2 text-sm font-bold text-rose-700 transition hover:bg-rose-100 hover:border-rose-400 cursor-pointer"
        >
          <svg
            className="h-4 w-4"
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

      <ListingForm listing={listing} />

      <ConfirmDeleteModal
        isOpen={showDeleteModal}
        crop={listing.crop}
        isDeleting={isDeleting}
        error={deleteError}
        onClose={() => {
          if (!isDeleting) setShowDeleteModal(false);
        }}
        onConfirm={handleDeleteConfirm}
      />
    </div>
  );
}

export default function EditListingPage() {
  return (
    <RequireAuth roles={['FARMER']}>
      <EditListing />
    </RequireAuth>
  );
}
