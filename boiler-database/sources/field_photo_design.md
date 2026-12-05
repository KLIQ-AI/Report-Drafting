# Field photos: adding a missing boiler once, for all users (design only)

## Trigger
The technician scans a typeplate and HeatScan finds no match above the confidence threshold, or the technician corrects a wrong match. The app then offers "Voeg dit toestel toe".

## What the technician captures (≤ 30 seconds)
1. **Typeplate photo** (required): sharp, whole plate. The app checks blur and glare on the device and asks for a retake if needed.
2. **Front photo** of the appliance (required): whole casing, door closed.
3. **Optional:** a photo of the burner plate (oil/gas burner), the control panel, or the energy label.
4. The app pre-fills fields from OCR. The technician confirms or corrects only: **brand, model, serial number, fuel, combi/heat-only**. Everything else stays OCR-only, so it doesn't slow down the visit.

## What is stored (`field_submissions`)
- photos (originals + crops), OCR raw JSON, proposed values, the nearest DB candidates shown and the technician's choice
- pseudonymous technician id + company id; **no address, no customer name, no GPS** (strip EXIF on upload)
- app version, timestamp

## Review step (before anything reaches the shared database)
1. **Automatic checks:** brand known? model string plausible for that brand (regex per brand)? CE/PIN format valid? does a near-duplicate already exist (fuzzy on brand + model_norm, image hash)?
2. **Clustering:** several submissions of the same unknown model are grouped. Two independent technicians agreeing → fast-track.
3. **Human reviewer** (KLIQ, later trusted senior technicians): sees photos side by side with the OCR and the candidates, and then (a) approves as a new model, (b) merges as an alias of an existing model, or (c) rejects. Target: under 48 h.
4. **Look up an official source** for the new model where possible (EPREL, manufacturer manual). The field photo proves the model exists; the official source fills the specs.

## Provenance
- New source row `field_photos`. Each value approved from a photo gets a `provenance` row with `source_id='field_photos'`, `url='heatscan://submission/<id>'`, the review date and the reviewer.
- Confidence for photo-only models = `low` until confirmed by a second submission or an official document.
- Field photos are **our own data** (the technician's photo, with consent in the app terms), so they can also train the visual matcher. This is the one image class without the manufacturer-copyright restriction.

## Feedback loop
The technician gets a notification "Toestel toegevoegd, bedankt". The model becomes matchable for all users right after approval. Counting submissions per technician gives us a contributor leaderboard (an engagement lever for sales).
