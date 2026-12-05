const { transform } = require('@expo/metro-config/babel-transformer');

exports.transform = input => {
  if (!input.filename.endsWith('.svg')) return transform(input);
  return transform({ ...input, src: 'module.exports = ' + JSON.stringify(input.src) + ';' });
};
