"use client";

import React from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { Activity, Database, FlaskConical, FolderKanban, ShieldCheck } from "lucide-react";

const NAV_ITEMS = [
  { href: "/", label: "Overview", icon: Activity },
  { href: "/projects", label: "Projects", icon: FolderKanban },
  { href: "/datasets", label: "Datasets", icon: Database },
  { href: "/evaluators", label: "Evaluators", icon: ShieldCheck },
  { href: "/experiments", label: "Experiments", icon: FlaskConical },
];

export function Sidebar() {
  const pathname = usePathname();

  return (
    <aside className="w-60 shrink-0 border-r border-slate-800 bg-slate-950 p-5 flex flex-col justify-between">
      <div className="space-y-6">
        <div className="flex items-center gap-2 px-2">
          <div className="h-7 w-7 rounded-lg bg-sky-500/20 border border-sky-400/40 flex items-center justify-center text-sky-400 font-bold text-sm">
            EF
          </div>
          <span className="font-semibold tracking-tight text-white">EvalForge</span>
        </div>
        <nav className="space-y-1">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = pathname === item.href;
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`flex items-center gap-3 px-3 py-2 rounded-lg text-sm transition-colors ${
                  active
                    ? "bg-sky-500/15 text-sky-300 border border-sky-500/30"
                    : "text-slate-400 hover:text-slate-200 hover:bg-slate-900"
                }`}
              >
                <Icon className="h-4 w-4" />
                {item.label}
              </Link>
            );
          })}
        </nav>
      </div>
      <div className="text-xs text-slate-500 px-2">EvalForge EaaS v0.1.0</div>
    </aside>
  );
}
