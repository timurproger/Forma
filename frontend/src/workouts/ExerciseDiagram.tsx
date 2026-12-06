/// <reference types="expo/types/metro-require" />

import { Component, useMemo, useState, type ReactNode } from 'react';
import { Platform, View } from 'react-native';
import { parse, SvgAst } from 'react-native-svg';

const diagrams = require.context('../../static/exercises', false, /\.svg$/);
const diagramPaths = new Set(diagrams.keys());
const standardSource = require<string>('../../static/exercises/custom.svg');

const size = { width: 80, height: 60 };
const placeholder = <View style={size} />;

class DiagramBoundary extends Component<{ children: ReactNode; fallback: ReactNode }> {
  state = { failed: false };

  static getDerivedStateFromError() {
    return { failed: true };
  }

  render() {
    return this.state.failed ? this.props.fallback : this.props.children;
  }
}

function WebDiagram({ source }: { source: string }) {
  const [failedSource, setFailedSource] = useState<string>();
  const uri = failedSource === source ? standardSource : source;
  if (failedSource === standardSource) return placeholder;
  return <img src={uri} alt="" {...size} onError={() => setFailedSource(uri)} />;
}

function NativeDiagram({ source, fallback }: { source: string; fallback: ReactNode }) {
  const ast = useMemo(() => {
    try {
      const root = parse(source);
      return root?.tag === 'svg' && root.children.length > 0 ? root : null;
    } catch {
      return null;
    }
  }, [source]);
  return ast ? <SvgAst ast={ast} override={{ ...size, pointerEvents: 'none' }} /> : fallback;
}

export function ExerciseDiagram({ slug }: { slug?: string }) {
  const path = `./${slug}.svg`;
  const source = slug && diagramPaths.has(path) ? diagrams<string>(path) : standardSource;
  if (Platform.OS === 'web') return <WebDiagram key={source} source={source} />;

  const standard = (
    <DiagramBoundary fallback={placeholder}>
      <NativeDiagram source={standardSource} fallback={placeholder} />
    </DiagramBoundary>
  );
  return source === standardSource ? standard : (
    <DiagramBoundary key={source} fallback={standard}>
      <NativeDiagram source={source} fallback={standard} />
    </DiagramBoundary>
  );
}
