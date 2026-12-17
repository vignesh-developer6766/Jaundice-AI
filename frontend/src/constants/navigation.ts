export interface NavRouteItem {
  path: string;
  label: string;
  shortDescription: string;
  pageTitle: string;
}

export const NAV_ROUTES: readonly NavRouteItem[] = [
  {
    path: '/',
    label: 'Home',
    shortDescription: 'Project overview and workflow',
    pageTitle: 'Home | Jaundice AI',
  },
  {
    path: '/dashboard',
    label: 'Dashboard',
    shortDescription: 'Workspace summary & ILPD overview',
    pageTitle: 'Dashboard | Jaundice AI',
  },
  {
    path: '/assessment',
    label: 'Patient Assessment',
    shortDescription: 'Enter 10 ILPD lab parameters',
    pageTitle: 'Patient Assessment | Jaundice AI',
  },
  {
    path: '/results',
    label: 'Prediction Results',
    shortDescription: 'View experimental classification output',
    pageTitle: 'Prediction Results | Jaundice AI',
  },
  {
    path: '/model',
    label: 'About ML Model',
    shortDescription: 'Pipeline architecture & training notes',
    pageTitle: 'About ML Model | Jaundice AI',
  },
  {
    path: '/dataset',
    label: 'Dataset & Info',
    shortDescription: 'UCI ILPD structure & preprocessing',
    pageTitle: 'Dataset & Project Info | Jaundice AI',
  },
  {
    path: '/disclaimer',
    label: 'Disclaimer & Privacy',
    shortDescription: 'Scientific limits & zero-storage policy',
    pageTitle: 'Disclaimer & Privacy | Jaundice AI',
  },
] as const;
