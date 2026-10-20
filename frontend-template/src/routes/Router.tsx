// eslint-disable-next-line @typescript-eslint/ban-ts-comment
// @ts-ignore
import { lazy } from 'react';
import { Navigate, createBrowserRouter } from 'react-router';
import Loadable from '../layouts/full/shared/loadable/Loadable';

/* Layouts */
const FullLayout = Loadable(lazy(() => import('../layouts/full/FullLayout')));
const BlankLayout = Loadable(lazy(() => import('../layouts/blank/BlankLayout')));

/* GlucoTwin AI pages */
const CommandCenter = Loadable(lazy(() => import('../views/dashboards/modern/index')));
const TwinExplorer = Loadable(lazy(() => import('../views/glucotwin/TwinExplorer')));
const SimulationLab = Loadable(lazy(() => import('../views/glucotwin/SimulationLab')));
const ModelIntelligenceLab = Loadable(lazy(() => import('../views/glucotwin/ModelIntelligenceLab')));
const SecureWorkspace = Loadable(lazy(() => import('../views/glucotwin/SecureWorkspace')));

/* Auth */
const Error = Loadable(lazy(() => import('../views/auth/error')));
const Maintainance = Loadable(lazy(() => import('../views/auth/maintenance')));

const Router = [
  {
    path: '/',
    element: <FullLayout />,
    children: [
      { path: '/',                 element: <CommandCenter /> },
      { path: '/twin-explorer',    element: <TwinExplorer /> },
      { path: '/simulation-lab',   element: <SimulationLab /> },
      { path: '/model-intelligence', element: <ModelIntelligenceLab /> },
      { path: '/secure-workspace', element: <SecureWorkspace /> },
      { path: '*',                 element: <Navigate to="/auth/404" /> },
    ],
  },
  {
    path: '/',
    element: <BlankLayout />,
    children: [
      { path: '/auth/maintenance', element: <Maintainance /> },
      { path: '404',               element: <Error /> },
      { path: '/auth/404',         element: <Error /> },
      { path: '*',                 element: <Navigate to="/auth/404" /> },
    ],
  },
];

const router = createBrowserRouter(Router);

export default router;
