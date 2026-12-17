# OCR local — licences et provenance

- Tesseract.js 6.0.1 est distribué sous Apache-2.0; son texte de licence est conservé dans `LICENSE.tesseract.js.txt`.
- Tesseract.js-core 6.0.0 est distribué sous Apache-2.0; son texte de licence est conservé dans `LICENSE.tesseract.js-core.txt`.
- Le modèle anglais `eng.traineddata.gz` est la ressource linguistique Tesseract 4.0.0 utilisée par le moteur.

Sources des fichiers :

- https://registry.npmjs.org/tesseract.js/-/tesseract.js-6.0.1.tgz
- https://registry.npmjs.org/tesseract.js-core/-/tesseract.js-core-6.0.0.tgz
- https://tessdata.projectnaptha.com/4.0.0/eng.traineddata.gz

Le moteur et le modèle sont servis depuis les fichiers du projet. L’image sélectionnée reste dans le navigateur pendant l’OCR et n’est pas envoyée à ces sources.
