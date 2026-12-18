import { BrowserRouter, Route, Routes } from "react-router-dom";
import { AuthProvider } from "./auth-context.jsx";
import Layout from "./components/Layout.jsx";
import RequireAuth from "./components/RequireAuth.jsx";
import AccountPage from "./pages/AccountPage.jsx";
import CategoriesPage from "./pages/CategoriesPage.jsx";
import CategoryPage from "./pages/CategoryPage.jsx";
import ExplorePage from "./pages/ExplorePage.jsx";
import HabitPage from "./pages/HabitPage.jsx";
import HabitsPage from "./pages/HabitsPage.jsx";
import HomePage from "./pages/HomePage.jsx";
import LoginPage from "./pages/LoginPage.jsx";
import NotFoundPage from "./pages/NotFoundPage.jsx";
import PublicHabitPage from "./pages/PublicHabitPage.jsx";
import SignupPage from "./pages/SignupPage.jsx";

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route element={<Layout />}>
            <Route index element={<HomePage />} />
            <Route path="explore" element={<ExplorePage />} />
            <Route path="explore/:habitId" element={<PublicHabitPage />} />
            <Route path="login" element={<LoginPage />} />
            <Route path="signup" element={<SignupPage />} />
            <Route
              path="habits"
              element={
                <RequireAuth>
                  <HabitsPage />
                </RequireAuth>
              }
            />
            <Route
              path="habits/:habitId"
              element={
                <RequireAuth>
                  <HabitPage />
                </RequireAuth>
              }
            />
            <Route
              path="categories"
              element={
                <RequireAuth>
                  <CategoriesPage />
                </RequireAuth>
              }
            />
            <Route
              path="categories/:categoryId"
              element={
                <RequireAuth>
                  <CategoryPage />
                </RequireAuth>
              }
            />
            <Route
              path="account"
              element={
                <RequireAuth>
                  <AccountPage />
                </RequireAuth>
              }
            />
            <Route path="*" element={<NotFoundPage />} />
          </Route>
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  );
}
