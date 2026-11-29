'use client';

import { Button, Card, Alert, Spinner } from '@/components/ui';
import { useLocale } from '@/features/i18n/locale-context';

export function ConfirmDeleteModal({
  isOpen,
  onClose,
  onConfirm,
  crop,
  isDeleting = false,
  error = '',
}: {
  isOpen: boolean;
  onClose: () => void;
  onConfirm: () => void;
  crop: string;
  isDeleting?: boolean;
  error?: string;
}) {
  const { t } = useLocale();

  if (!isOpen) return null;

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="delete-dialog-title"
      className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-forest/60 backdrop-blur-xs"
    >
      <Card className="w-full max-w-md space-y-4 border-rose-200/80 shadow-2xl bg-paper p-6">
        <div className="flex items-start gap-3">
          <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-rose-100 text-rose-700">
            <svg
              className="h-5 w-5"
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
          </div>
          <div className="space-y-1">
            <h2 id="delete-dialog-title" className="font-display text-xl font-bold text-forest">
              {t('listing.deleteConfirmTitle')}
            </h2>
            <p className="text-sm text-ink/75 leading-relaxed">
              {t('listing.deleteConfirmBody', { crop })}
            </p>
          </div>
        </div>

        {error ? <Alert>{error}</Alert> : null}

        <div className="flex items-center justify-end gap-3 pt-3">
          <Button
            type="button"
            variant="secondary"
            onClick={onClose}
            disabled={isDeleting}
          >
            {t('order.actions.cancel')}
          </Button>
          <button
            type="button"
            onClick={onConfirm}
            disabled={isDeleting}
            className="inline-flex items-center justify-center gap-2 rounded-xl bg-rose-600 px-4 py-2.5 text-sm font-bold text-white shadow-xs transition hover:bg-rose-700 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-rose-600 disabled:opacity-50 cursor-pointer"
          >
            {isDeleting ? <Spinner /> : null}
            <span>{t('listing.deleteConfirmButton')}</span>
          </button>
        </div>
      </Card>
    </div>
  );
}
