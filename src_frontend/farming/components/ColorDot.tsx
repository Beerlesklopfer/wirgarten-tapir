import React from "react";

const ColorDot: React.FC<{ color: string; title?: string }> = ({
  color,
  title,
}) => (
  <span
    title={title}
    style={{
      display: "inline-block",
      width: "0.9em",
      height: "0.9em",
      borderRadius: "50%",
      backgroundColor: color,
      border: "1px solid rgba(0, 0, 0, 0.25)",
      verticalAlign: "middle",
    }}
  />
);

export default ColorDot;
