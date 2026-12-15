import { toQR } from 'toqr';

export function encodeProfileQr(url: string) {
  const matrix = toQR(url);
  const size = Math.sqrt(matrix.length);
  const margin = 4;
  const modules: string[] = [];
  matrix.forEach((value, index) => {
    if (value) {
      const x = index % size + margin;
      const y = Math.floor(index / size) + margin;
      modules.push(`M${x} ${y}h1v1h-1z`);
    }
  });
  return { extent: size + 2 * margin, path: modules.join('') };
}
