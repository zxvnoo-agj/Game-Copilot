import { useState, useEffect, useCallback, useRef } from 'react';
import { AgentState } from '../services/websocket';
import { 
  pixelPetData, 
  getPixelColor, 
  PetAnimationType, 
  animationFrames 
} from '../data/pixelPetData';

interface PixelPetProps {
  state: AgentState;
  onClick: () => void;
  onContextMenu?: (e: React.MouseEvent) => void;
  scale?: number;
  isRecallingMemory?: boolean;  // Memory recall state
}

export default function PixelPet({ state, onClick, onContextMenu, scale = 4, isRecallingMemory = false }: PixelPetProps) {
  const [currentFrameIndex, setCurrentFrameIndex] = useState(0);
  const [currentAnimation, setCurrentAnimation] = useState<PetAnimationType>('idle');
  const animationRef = useRef<number | null>(null);
  const lastFrameTimeRef = useRef<number>(0);
  
  // Animation frame duration in ms
  const FRAME_DURATION = 500;

  // Map agent state to pet animation
  const getAnimationForState = useCallback((): PetAnimationType => {
    switch (state) {
      case 'listening':
        return 'idle'; // For MVP, use idle. Future: could be 'listening'
      case 'processing':
        return 'idle'; // For MVP, use idle. Future: could be 'thinking'
      case 'responding':
        return 'idle'; // For MVP, use idle. Future: could be 'talking'
      case 'error':
        return 'idle'; // For MVP, use idle. Future: could be 'sad'
      case 'idle':
      default:
        return 'idle';
    }
  }, [state]);

  // Animation loop
  useEffect(() => {
    const animate = (timestamp: number) => {
      if (timestamp - lastFrameTimeRef.current >= FRAME_DURATION) {
        const frameNames = animationFrames[currentAnimation];
        setCurrentFrameIndex((prev) => (prev + 1) % frameNames.length);
        lastFrameTimeRef.current = timestamp;
      }
      animationRef.current = requestAnimationFrame(animate);
    };

    animationRef.current = requestAnimationFrame(animate);

    return () => {
      if (animationRef.current) {
        cancelAnimationFrame(animationRef.current);
      }
    };
  }, [currentAnimation]);

  // Update animation when state changes
  useEffect(() => {
    setCurrentAnimation(getAnimationForState());
  }, [state, getAnimationForState]);

  // Get current frame pixels
  const getCurrentFramePixels = () => {
    const frameNames = animationFrames[currentAnimation];
    const frameName = frameNames[currentFrameIndex % frameNames.length];
    const frame = pixelPetData.frames.find(f => f.name === frameName);
    return frame?.pixels || pixelPetData.frames[0].pixels;
  };

  const pixels = getCurrentFramePixels();
  const pixelSize = scale;
  const canvasWidth = pixelPetData.size[0] * pixelSize;
  const canvasHeight = pixelPetData.size[1] * pixelSize;

  // Generate SVG for the pixel art
  const renderPixelArt = () => {
    return pixels.map((row, rowIndex) => 
      row.map((colorName, colIndex) => {
        if (colorName === 'bg') return null;
        
        const color = getPixelColor(colorName);
        return (
          <rect
            key={`${rowIndex}-${colIndex}`}
            x={colIndex * pixelSize}
            y={rowIndex * pixelSize}
            width={pixelSize}
            height={pixelSize}
            fill={color}
            shapeRendering="crispEdges"
          />
        );
      })
    ).flat().filter(Boolean);
  };

  // Get state-based visual effects
  const getStateEffect = () => {
    switch (state) {
      case 'listening':
        return { filter: 'drop-shadow(0 0 8px rgba(50, 205, 50, 0.6))', transform: 'scale(1.05)' };
      case 'processing':
        return { filter: 'drop-shadow(0 0 8px rgba(255, 193, 7, 0.6))', transform: 'scale(1.02)' };
      case 'responding':
        return { filter: 'drop-shadow(0 0 10px rgba(33, 150, 243, 0.7))', transform: 'scale(1.08)' };
      case 'error':
        return { filter: 'drop-shadow(0 0 8px rgba(244, 67, 54, 0.6))', transform: 'scale(0.98)' };
      default:
        return { filter: 'none', transform: 'scale(1)' };
    }
  };

  const stateEffect = getStateEffect();

  const handleContextMenu = (e: React.MouseEvent) => {
    e.preventDefault();
    onContextMenu?.(e);
  };

  return (
    <div 
      className="pixel-pet-container"
      onClick={onClick}
      onContextMenu={handleContextMenu}
      style={{
        position: 'fixed',
        bottom: '20px',
        right: '20px',
        width: canvasWidth,
        height: canvasHeight,
        cursor: 'pointer',
        userSelect: 'none',
        zIndex: 1000,
        transition: 'transform 0.2s ease, filter 0.2s ease',
        ...stateEffect
      }}
    >
      <svg
        width={canvasWidth}
        height={canvasHeight}
        viewBox={`0 0 ${canvasWidth} ${canvasHeight}`}
        style={{
          display: 'block',
          imageRendering: 'pixelated'
        }}
      >
        {renderPixelArt()}
      </svg>
      
      {/* Memory recall indicator */}
      {isRecallingMemory && (
        <div
          style={{
            position: 'absolute',
            top: '-8px',
            right: '-8px',
            width: '24px',
            height: '24px',
            borderRadius: '50%',
            background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            boxShadow: '0 0 10px rgba(102, 126, 234, 0.6)',
            animation: 'pulse 1.5s ease-in-out infinite',
            zIndex: 1001,
          }}
          title="Recalling memories..."
        >
          <svg
            width="14"
            height="14"
            viewBox="0 0 24 24"
            fill="none"
            stroke="white"
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
          >
            <path d="M12 2L2 7l10 5 10-5-10-5z" />
            <path d="M2 17l10 5 10-5" />
            <path d="M2 12l10 5 10-5" />
          </svg>
        </div>
      )}
      
      <style>{`
        @keyframes pulse {
          0%, 100% { transform: scale(1); opacity: 1; }
          50% { transform: scale(1.1); opacity: 0.8; }
        }
      `}</style>
    </div>
  );
}
