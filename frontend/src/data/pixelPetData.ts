// Pixel art data for the pet character
// Generated from user-provided JSON

export interface PixelFrame {
  name: string;
  pixels: string[][];
}

export interface PixelPalette {
  [key: string]: [number, number, number, number];
}

export interface PixelPetData {
  size: [number, number];
  palette: PixelPalette;
  frames: PixelFrame[];
}

export const pixelPetData: PixelPetData = {
  size: [32, 32],
  palette: {
    bg: [0, 0, 0, 0],
    fur: [119, 136, 153, 255],
    dark: [47, 79, 79, 255],
    white: [240, 248, 255, 255],
    eye: [50, 205, 50, 255],
    nose: [255, 192, 203, 255],
    ear: [255, 182, 193, 255]
  },
  frames: [
    {
      name: 'idle1',
      pixels: [
        ["bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg"],
        ["bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg"],
        ["bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg"],
        ["bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg"],
        ["bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg"],
        ["bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","dark","bg","bg","bg","bg","bg","bg","bg","bg","dark","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg"],
        ["bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","dark","fur","dark","bg","bg","bg","bg","bg","bg","dark","fur","dark","bg","bg","bg","bg","bg","bg","bg"],
        ["bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","dark","fur","ear","fur","dark","bg","bg","bg","bg","dark","fur","ear","fur","dark","bg","bg","bg","bg","bg","bg","bg"],
        ["bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","dark","fur","fur","ear","fur","fur","dark","dark","dark","dark","fur","fur","ear","fur","fur","dark","bg","bg","bg","bg","bg","bg"],
        ["bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","dark","fur","fur","fur","fur","fur","fur","fur","fur","fur","fur","fur","fur","fur","fur","dark","bg","bg","bg","bg","bg","bg"],
        ["bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","dark","fur","fur","fur","fur","fur","fur","fur","fur","fur","fur","fur","fur","fur","fur","dark","bg","bg","bg","bg","bg","bg"],
        ["bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","dark","fur","fur","dark","eye","eye","eye","eye","eye","eye","eye","eye","dark","fur","fur","dark","bg","bg","bg","bg","bg","bg"],
        ["bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","dark","fur","fur","dark","eye","eye","eye","eye","eye","eye","eye","eye","dark","fur","fur","dark","bg","bg","bg","bg","bg","bg"],
        ["bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","dark","fur","fur","dark","eye","eye","dark","dark","dark","dark","eye","eye","dark","fur","fur","dark","bg","bg","bg","bg","bg","bg"],
        ["bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","dark","fur","fur","fur","fur","fur","fur","fur","fur","fur","fur","fur","fur","dark","bg","bg","bg","bg","bg","bg","bg"],
        ["bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","dark","fur","fur","fur","fur","nose","fur","fur","nose","fur","fur","fur","fur","dark","bg","bg","bg","bg","bg","bg","bg"],
        ["bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","dark","fur","fur","fur","fur","white","white","fur","fur","fur","fur","dark","bg","bg","bg","bg","bg","bg","bg"],
        ["bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","dark","fur","fur","fur","fur","white","white","fur","fur","fur","fur","dark","bg","bg","bg","bg","bg","bg","bg"],
        ["bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","dark","fur","fur","fur","fur","white","white","white","white","fur","fur","fur","fur","dark","bg","bg","bg","bg","bg","bg","bg"],
        ["bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","dark","fur","fur","fur","fur","fur","white","white","white","white","fur","fur","fur","fur","fur","dark","bg","bg","bg","bg","bg","bg"],
        ["bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","dark","fur","fur","fur","fur","fur","white","white","white","white","fur","fur","fur","fur","fur","dark","bg","bg","bg","bg","bg","bg"],
        ["bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","dark","fur","fur","fur","fur","fur","white","white","white","white","fur","fur","fur","fur","fur","dark","bg","bg","bg","bg","bg","bg"],
        ["bg","bg","bg","bg","bg","bg","bg","bg","dark","fur","fur","fur","fur","fur","fur","white","white","white","white","fur","fur","fur","fur","fur","fur","dark","bg","bg","bg","bg","bg","bg"],
        ["bg","bg","bg","bg","bg","bg","bg","bg","dark","fur","fur","fur","fur","fur","fur","white","white","white","white","fur","fur","fur","fur","fur","fur","dark","bg","bg","bg","bg","bg","bg"],
        ["bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","dark","dark","dark","dark","dark","dark","white","white","white","white","dark","dark","dark","dark","dark","dark","bg","bg","bg","bg","bg","bg"],
        ["bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","dark","dark","bg","bg","dark","dark","bg","bg","bg","bg","bg","bg","bg","bg","bg"],
        ["bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg"],
        ["bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg"],
        ["bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg"],
        ["bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg"],
        ["bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg"],
        ["bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg"]
      ]
    },
    {
      name: 'idle2',
      pixels: [
        ["bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg"],
        ["bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg"],
        ["bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg"],
        ["bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg"],
        ["bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg"],
        ["bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","dark","bg","bg","bg","bg","bg","bg","bg","bg","dark","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg"],
        ["bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","dark","fur","dark","bg","bg","bg","bg","bg","bg","dark","fur","dark","bg","bg","bg","bg","bg","bg","bg"],
        ["bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","dark","fur","ear","fur","dark","bg","bg","bg","bg","dark","fur","ear","fur","dark","bg","bg","bg","bg","bg","bg","bg"],
        ["bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","dark","fur","fur","ear","fur","fur","dark","dark","dark","dark","fur","fur","ear","fur","fur","dark","bg","bg","bg","bg","bg","bg"],
        ["bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","dark","fur","fur","fur","fur","fur","fur","fur","fur","fur","fur","fur","fur","fur","fur","dark","bg","bg","bg","bg","bg","bg"],
        ["bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","dark","fur","fur","fur","fur","fur","fur","fur","fur","fur","fur","fur","fur","fur","fur","dark","bg","bg","bg","bg","bg","bg"],
        ["bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","dark","fur","fur","dark","eye","eye","eye","eye","eye","eye","eye","eye","dark","fur","fur","dark","bg","bg","bg","bg","bg","bg"],
        ["bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","dark","fur","fur","dark","dark","dark","dark","dark","dark","dark","dark","dark","dark","fur","fur","dark","bg","bg","bg","bg","bg","bg"],
        ["bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","dark","fur","fur","dark","eye","eye","dark","dark","dark","dark","eye","eye","dark","fur","fur","dark","bg","bg","bg","bg","bg","bg"],
        ["bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","dark","fur","fur","fur","fur","fur","fur","fur","fur","fur","fur","fur","fur","dark","bg","bg","bg","bg","bg","bg","bg"],
        ["bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","dark","fur","fur","fur","fur","nose","fur","fur","nose","fur","fur","fur","fur","dark","bg","bg","bg","bg","bg","bg","bg"],
        ["bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","dark","fur","fur","fur","fur","white","white","fur","fur","fur","fur","dark","bg","bg","bg","bg","bg","bg","bg"],
        ["bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","dark","fur","fur","fur","fur","white","white","fur","fur","fur","fur","dark","bg","bg","bg","bg","bg","bg","bg"],
        ["bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","dark","fur","fur","fur","fur","white","white","white","white","fur","fur","fur","fur","dark","bg","bg","bg","bg","bg","bg","bg"],
        ["bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","dark","fur","fur","fur","fur","fur","white","white","white","white","fur","fur","fur","fur","fur","dark","bg","bg","bg","bg","bg","bg"],
        ["bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","dark","fur","fur","fur","fur","fur","white","white","white","white","fur","fur","fur","fur","fur","dark","bg","bg","bg","bg","bg","bg"],
        ["bg","bg","bg","bg","bg","bg","bg","bg","bg","dark","fur","fur","fur","fur","fur","white","white","white","white","fur","fur","fur","fur","fur","dark","bg","dark","bg","bg","bg","bg","bg"],
        ["bg","bg","bg","bg","bg","bg","bg","bg","dark","fur","fur","fur","fur","fur","fur","white","white","white","white","fur","fur","fur","fur","fur","fur","dark","dark","bg","bg","bg","bg","bg"],
        ["bg","bg","bg","bg","bg","bg","bg","bg","dark","fur","fur","fur","fur","fur","fur","white","white","white","white","fur","fur","fur","fur","fur","fur","dark","bg","bg","bg","bg","bg","bg"],
        ["bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","dark","dark","dark","dark","dark","dark","white","white","white","white","dark","dark","dark","dark","dark","dark","bg","bg","bg","bg","bg","bg"],
        ["bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","dark","dark","bg","bg","dark","dark","bg","bg","bg","bg","bg","bg","bg","bg","bg"],
        ["bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg"],
        ["bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg"],
        ["bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg"],
        ["bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg"],
        ["bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg","bg"]
      ]
    }
  ]
};

// Animation types for extensibility
export type PetAnimationType = 'idle' | 'walking' | 'drinking' | 'eating' | 'sleeping' | 'playing';

// Map animation types to frame names (for MVP, only idle is implemented)
export const animationFrames: Record<PetAnimationType, string[]> = {
  idle: ['idle1', 'idle2'],
  walking: ['idle1', 'idle2'], // Placeholder for future implementation
  drinking: ['idle1', 'idle2'], // Placeholder for future implementation
  eating: ['idle1', 'idle2'], // Placeholder for future implementation
  sleeping: ['idle1', 'idle2'], // Placeholder for future implementation
  playing: ['idle1', 'idle2'] // Placeholder for future implementation
};

// Helper function to get color from palette
export function getPixelColor(colorName: string): string {
  const color = pixelPetData.palette[colorName];
  if (!color) return 'transparent';
  const [r, g, b, a] = color;
  return `rgba(${r}, ${g}, ${b}, ${a / 255})`;
}
