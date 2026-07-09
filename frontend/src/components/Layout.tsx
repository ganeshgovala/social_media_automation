import { NavLink, Outlet } from "react-router-dom";
import {
  LayoutDashboard,
  Sparkles,
  FileText,
  Clock,
  BarChart3,
  Brain,
  CalendarRange,
  CalendarDays,
  Target,
  Users,
  type LucideIcon,
} from "lucide-react";

const links: { to: string; label: string; icon: LucideIcon; end?: boolean }[] = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard, end: true },
  { to: "/generate", label: "Generate", icon: Sparkles },
  { to: "/drafts", label: "Drafts", icon: FileText },
  { to: "/calendar", label: "Calendar", icon: CalendarDays },
  { to: "/history", label: "History", icon: Clock },
  { to: "/analytics", label: "Analytics", icon: BarChart3 },
  { to: "/intelligence", label: "Intelligence", icon: Brain },
  { to: "/strategy", label: "Strategy", icon: Target },
  { to: "/reports", label: "Reports", icon: CalendarRange },
  { to: "/profile", label: "Profile", icon: Users },
];

export default function Layout() {
  return (
    <div className="min-h-screen flex">
      <aside className="w-56 bg-white border-r border-black/5 p-4">
        <div className="flex items-center gap-2 text-brand font-bold text-lg mb-6">
          <Sparkles size={20} /> Social Auto
        </div>
        <nav className="flex flex-col gap-1">
          {links.map((l) => {
            const Icon = l.icon;
            return (
              <NavLink
                key={l.to}
                to={l.to}
                end={l.end}
                className={({ isActive }) =>
                  `flex items-center gap-2 px-3 py-2 rounded-md text-sm ${
                    isActive ? "bg-brand text-white" : "hover:bg-black/5"
                  }`
                }
              >
                <Icon size={16} />
                {l.label}
              </NavLink>
            );
          })}
        </nav>
      </aside>
      <main className="flex-1 min-w-0 px-8 py-8 lg:px-12">
        <div className="mx-auto w-full max-w-[1600px]">
          <Outlet />
        </div>
      </main>
    </div>
  );
}
