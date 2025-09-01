import React, { forwardRef } from 'react'

interface FabricCanvasProps {
  width: number
  height: number
  className?: string
  style?: React.CSSProperties
}

export const FabricCanvas = forwardRef<HTMLCanvasElement, FabricCanvasProps>(
  ({ width, height, className, style }, ref) => {
    return (
      <canvas
        ref={ref}
        width={width}
        height={height}
        className={className}
        style={style}
      />
    )
  }
)

FabricCanvas.displayName = 'FabricCanvas'