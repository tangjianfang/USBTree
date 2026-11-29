// 保守压缩：保留文字、样式与 viewBox；不转曲、不合并路径以外的结构
module.exports = {
  multipass: true,
  floatPrecision: 2,
  plugins: [
    { name: 'preset-default', params: { overrides: { removeViewBox: false, inlineStyles: false, minifyStyles: false, cleanupIds: false, convertShapeToPath: false } } },
  ],
};
