import { AgentState } from '../services/websocket'
import PixelPet from './PixelPet'

interface PetProps {
  state: AgentState
  onClick: () => void
  onContextMenu?: (e: React.MouseEvent) => void
  isRecallingMemory?: boolean
}

export default function Pet({ state, onClick, onContextMenu, isRecallingMemory }: PetProps) {
  return (
    <PixelPet 
      state={state} 
      onClick={onClick} 
      onContextMenu={onContextMenu}
      isRecallingMemory={isRecallingMemory}
      scale={4} 
    />
  )
}