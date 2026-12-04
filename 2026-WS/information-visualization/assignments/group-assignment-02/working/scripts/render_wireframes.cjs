/* Run with bundled Node, NODE_PATH set to bundled modules, and FONTCONFIG_FILE
 * pointing to sketch-fonts.conf. SVG remains the editable source. */
const sharp = require('sharp');
const fs = require('fs');
const path = require('path');
const folder = path.resolve(__dirname, '../sketches');
const outputFolder = path.resolve(__dirname, '../../output/sketches');
(async () => {
  fs.mkdirSync(outputFolder, { recursive: true });
  for (const name of ['01-growth-overview','02-compare-peers','03-emissions-accounting']) {
    await sharp(path.join(folder, name + '.svg'), {density: 144})
      .png().toFile(path.join(outputFolder, name + '.png'));
    console.log(name + '.png');
  }
})().catch(err => { console.error(err); process.exit(1); });
