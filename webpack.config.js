// Administraci (admin JS, Tailwind, admin JS zapnutých addonů) i společná pravidla dodává preset
// z @libormatejka/clown-core-assets. Web přidává jen svůj front.
const { createConfig } = require('@libormatejka/clown-core-assets/webpack');

module.exports = createConfig({
	rootDir: __dirname,
	entries: {
		front: 'assets/front.js',
		style: 'assets/front/css/style.css',
	},
});
