import { Link } from "react-router-dom";
import { useTitle } from "../hooks.js";

export default function NotFoundPage() {
  useTitle("Not found");
  return (
    <section className="narrow">
      <p className="eyebrow">Missing page</p>
      <h1 className="compact">That page is not here.</h1>
      <p className="lede">The address does not match a Streakline page.</p>
      <Link className="primary link-button" to="/">
        Back home
      </Link>
    </section>
  );
}
