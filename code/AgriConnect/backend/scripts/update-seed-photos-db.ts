import { getPrismaClient } from '../src/config/db.js';
import { DEMO_IDS } from '../prisma/seed-demo.js';

const prisma = getPrismaClient();

const updates: Record<string, string> = {
  [DEMO_IDS.listingGreenPeas]: 'https://upload.wikimedia.org/wikipedia/commons/9/91/Green_pea_pods.jpg',
  [DEMO_IDS.listingCardamom]: 'https://upload.wikimedia.org/wikipedia/commons/8/82/Green_Cardamom_Pods.jpg',
  [DEMO_IDS.listingMoong]: 'https://upload.wikimedia.org/wikipedia/commons/8/86/Mung_beans_%28Vigna_radiata%29.jpg',
  [DEMO_IDS.listingMustard]: 'https://upload.wikimedia.org/wikipedia/commons/3/35/Sa_yellow_mustard.jpg',
  [DEMO_IDS.listingChana]: 'https://upload.wikimedia.org/wikipedia/commons/e/e6/Chickpeas-whole-split.jpg',
  [DEMO_IDS.listingCumin]: 'https://upload.wikimedia.org/wikipedia/commons/6/61/Whole_Cumin_Seeds.jpg',
  [DEMO_IDS.listingTurmeric]: 'https://upload.wikimedia.org/wikipedia/commons/5/5b/Curcuma_longa_roots.jpg',
};

async function main() {
  console.log('Updating seed photos in database...');
  for (const [listingId, publicUrl] of Object.entries(updates)) {
    const listing = await prisma.listing.findUnique({ where: { id: listingId } });
    if (!listing) {
      console.warn(`Listing ${listingId} not found`);
      continue;
    }
    const photo = await prisma.listingPhoto.upsert({
      where: { listingId_sortOrder: { listingId, sortOrder: 0 } },
      create: { listingId, storagePath: `seed/${listing.crop.toLowerCase().replace(/\s+/g, '-')}.jpg`, publicUrl, sortOrder: 0 },
      update: { publicUrl },
    });
    console.log(`Updated ${listing.crop} (${listingId}): -> ${photo.publicUrl}`);
  }
  console.log('Successfully updated all seed photos in database.');
}

main()
  .catch((e) => {
    console.error('Failed to update photos:', e);
    process.exit(1);
  })
  .finally(() => process.exit(0));
