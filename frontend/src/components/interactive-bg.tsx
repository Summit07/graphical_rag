"use client";

import React, { useEffect, useState } from "react";

export function InteractiveBackground() {
  const [mousePos, setMousePos] = useState({ x: 50, y: 30 });

  useEffect(() => {
    const handleMouseMove = (e: MouseEvent) => {
      // Calculate normalized cursor position (percentages)
      const x = Math.round((e.clientX / window.innerWidth) * 100);
      const y = Math.round((e.clientY / window.innerHeight) * 100);
      setMousePos({ x, y });
    };

    window.addEventListener("mousemove", handleMouseMove, { passive: true });
    return () => window.removeEventListener("mousemove", handleMouseMove);
  }, []);

  return (
    <div className="fixed inset-0 pointer-events-none -z-10 overflow-hidden">
      {/* Background base mesh */}
      <div className="absolute inset-0 bg-gradient-to-tr from-slate-100 via-indigo-50/40 to-slate-100 dark:from-slate-950 dark:via-indigo-950/20 dark:to-slate-950 transition-colors duration-700" />

      {/* Primary animated gradient orb */}
      <div
        className="absolute w-[500px] h-[500px] rounded-full blur-3xl opacity-30 dark:opacity-20 bg-gradient-to-tr from-indigo-500 via-purple-500 to-pink-500 transition-all duration-700 ease-out"
        style={{
          top: `${mousePos.y * 0.6}%`,
          left: `${mousePos.x * 0.6}%`,
          transform: "translate(-50%, -50%)",
        }}
      />

      {/* Secondary ambient floating orb */}
      <div className="absolute top-1/4 -right-20 w-[450px] h-[450px] rounded-full blur-[100px] opacity-25 dark:opacity-15 bg-gradient-to-br from-cyan-400 via-sky-500 to-indigo-600 animate-float" />

      {/* Tertiary warm ambient orb */}
      <div className="absolute -bottom-20 left-1/3 w-[550px] h-[550px] rounded-full blur-[120px] opacity-20 dark:opacity-15 bg-gradient-to-tr from-fuchsia-500 via-rose-500 to-amber-400 animate-pulse-slow" />

      {/* Subtle grid pattern overlay */}
      <div
        className="absolute inset-0 opacity-[0.03] dark:opacity-[0.04]"
        style={{
          backgroundImage: `radial-gradient(currentColor 1px, transparent 1px)`,
          backgroundSize: "32px 32px",
        }}
      />
    </div>
  );
}

