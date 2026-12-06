const { transform } = require('@expo/metro-config/babel-transformer');

exports.transform = input => {
  if (!input.filename.endsWith('.svg')) return transform(input);
  const source = input.options.platform === 'web'
    ? 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(input.src)
    : input.src.replace(/\s(?:role|aria-label)="[^"]*"/g, '');
  return transform({ ...input, src: 'module.exports = ' + JSON.stringify(source) + ';' });
};
