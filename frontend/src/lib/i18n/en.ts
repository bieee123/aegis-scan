export type I18nKey =
  | "nav.chat"
  | "nav.home"
  | "nav.projects"
  | "nav.settings"
  | "nav.ai"
  | "nav.security"
  | "nav.profile"
  | "sidebar.newScan"
  | "sidebar.recentScans"
  | "sidebar.signOut"
  | "sidebar.signIn"
  | "settings.title"
  | "settings.subtitle"
  | "settings.appearance"
  | "settings.theme"
  | "settings.light"
  | "settings.dark"
  | "settings.system"
  | "settings.language"
  | "settings.english"
  | "settings.indonesia"
  | "settings.chinese"
  | "profile.title"
  | "profile.subtitle"
  | "profile.placeholder"
  | "profile.memberSince"
  | "profile.role"
  | "profile.stats"
  | "profile.totalScans"
  | "profile.completedScans"
  | "profile.latestScore"
  | "profile.averageScore"
  | "profile.recentScans"
  | "profile.noScans"
  | "profile.role.admin"
  | "profile.role.user"
  | "profile.role.guest"
  | "profile.role.editor";

export type Messages = Record<I18nKey, string>;

export const en: Messages = {
  "nav.chat": "Chat",
  "nav.home": "Home",
  "nav.projects": "Projects",
  "nav.settings": "Settings",
  "nav.ai": "AI Settings",
  "nav.security": "Security",
  "nav.profile": "Profile",
  "sidebar.newScan": "New scan",
  "sidebar.recentScans": "Recent scans",
  "sidebar.signOut": "Sign out",
  "sidebar.signIn": "Sign in",
  "settings.title": "Settings",
  "settings.subtitle": "Appearance and language preferences.",
  "settings.appearance": "Appearance",
  "settings.theme": "Theme",
  "settings.light": "Light",
  "settings.dark": "Dark",
  "settings.system": "System",
  "settings.language": "Language",
  "settings.english": "English",
  "settings.indonesia": "Indonesia",
  "settings.chinese": "中文",
  "profile.title": "Profile",
  "profile.subtitle": "Your account details.",
  "profile.placeholder": "Profile page is coming soon.",
  "profile.memberSince": "Member since",
  "profile.role": "Role",
  "profile.stats": "Scan statistics",
  "profile.totalScans": "Total scans",
  "profile.completedScans": "Completed",
  "profile.latestScore": "Latest score",
  "profile.averageScore": "Average score",
  "profile.recentScans": "Recent scans",
  "profile.noScans": "No scans yet.",
  "profile.role.admin": "Admin",
  "profile.role.user": "User",
  "profile.role.guest": "Guest",
  "profile.role.editor": "Editor",
};
