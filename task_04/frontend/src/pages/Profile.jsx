import { useEffect, useState } from "react";
import { changePassword, createProfile, getMe, updateProfile, updateUsername } from "../api.js";
import { useAuth } from "../auth.jsx";
import { formatError, formatWhen } from "../format.js";

export default function Profile() {
  const { user, updateUser } = useAuth();
  const [username, setUsername] = useState(user.username);
  const [usernameError, setUsernameError] = useState("");
  const [usernameMessage, setUsernameMessage] = useState("");
  const [usernamePending, setUsernamePending] = useState(false);

  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [passwordError, setPasswordError] = useState("");
  const [passwordMessage, setPasswordMessage] = useState("");
  const [passwordPending, setPasswordPending] = useState(false);

  const [fullName, setFullName] = useState(user.profile?.fullName || "");
  const [phone, setPhone] = useState(user.profile?.phone || "");
  const [bio, setBio] = useState(user.profile?.bio || "");
  const [profileError, setProfileError] = useState("");
  const [profileMessage, setProfileMessage] = useState("");
  const [profilePending, setProfilePending] = useState(false);

  useEffect(() => {
    document.title = "Profile — Attendance";
  }, []);

  useEffect(() => {
    setUsername(user.username);
  }, [user.username]);

  useEffect(() => {
    setFullName(user.profile?.fullName || "");
    setPhone(user.profile?.phone || "");
    setBio(user.profile?.bio || "");
  }, [user.profile]);

  async function saveUsername(event) {
    event.preventDefault();
    setUsernamePending(true);
    setUsernameError("");
    setUsernameMessage("");
    try {
      const updated = await updateUsername(username);
      updateUser(updated);
      setUsernameMessage("Username updated.");
    } catch (error) {
      setUsernameError(formatError(error));
    } finally {
      setUsernamePending(false);
    }
  }

  async function savePassword(event) {
    event.preventDefault();
    if (newPassword !== confirmPassword) {
      setPasswordError("New password and confirmation do not match.");
      setPasswordMessage("");
      return;
    }
    setPasswordPending(true);
    setPasswordError("");
    setPasswordMessage("");
    try {
      await changePassword({ currentPassword, newPassword });
      setCurrentPassword("");
      setNewPassword("");
      setConfirmPassword("");
      setPasswordMessage("Password updated. This sign-in stays active.");
    } catch (error) {
      setPasswordError(formatError(error));
    } finally {
      setPasswordPending(false);
    }
  }

  async function saveProfile(event) {
    event.preventDefault();
    setProfilePending(true);
    setProfileError("");
    setProfileMessage("");
    try {
      const body = {
        fullName: fullName.trim(),
        phone: phone.trim() || null,
        bio: bio.trim() || null,
      };
      if (user.profile) {
        await updateProfile(user.profile.id, body);
      } else {
        await createProfile({ ...body, userId: user.id });
      }
      updateUser(await getMe());
      setProfileMessage(user.profile ? "Profile updated." : "Profile created.");
    } catch (error) {
      setProfileError(formatError(error));
    } finally {
      setProfilePending(false);
    }
  }

  return (
    <section className="page">
      <p className="eyebrow">Profile</p>
      <h1>{user.profile?.fullName || user.username}</h1>
      <p className="lede">Your sign-in details and the one profile row linked to this account.</p>

      <dl className="facts">
        <div>
          <dt>Username</dt>
          <dd>{user.username}</dd>
        </div>
        <div>
          <dt>Email</dt>
          <dd>{user.email}</dd>
        </div>
        <div>
          <dt>Full name</dt>
          <dd>{user.profile?.fullName || "—"}</dd>
        </div>
        <div>
          <dt>Phone</dt>
          <dd>{user.profile?.phone || "—"}</dd>
        </div>
        <div>
          <dt>Member since</dt>
          <dd>{formatWhen(user.createdAt)}</dd>
        </div>
      </dl>

      <div className="split">
        <form className="card stack" onSubmit={saveUsername}>
          <h2>Change username</h2>
          {usernameError ? (
            <p className="banner error" role="alert">
              {usernameError}
            </p>
          ) : null}
          {usernameMessage ? (
            <p className="banner ok" role="status">
              {usernameMessage}
            </p>
          ) : null}
          <label className="field">
            <span>New username</span>
            <input
              autoComplete="username"
              value={username}
              onChange={(event) => {
                setUsername(event.target.value);
                setUsernameError("");
                setUsernameMessage("");
              }}
              required
              minLength={3}
              maxLength={30}
            />
          </label>
          <button className="button" type="submit" disabled={usernamePending}>
            {usernamePending ? "Saving…" : "Save username"}
          </button>
        </form>

        <form className="card stack" onSubmit={savePassword}>
          <h2>Change password</h2>
          {passwordError ? (
            <p className="banner error" role="alert">
              {passwordError}
            </p>
          ) : null}
          {passwordMessage ? (
            <p className="banner ok" role="status">
              {passwordMessage}
            </p>
          ) : null}
          <label className="field">
            <span>Current password</span>
            <input
              type="password"
              autoComplete="current-password"
              value={currentPassword}
              onChange={(event) => {
                setCurrentPassword(event.target.value);
                setPasswordError("");
                setPasswordMessage("");
              }}
              required
            />
          </label>
          <label className="field">
            <span>New password</span>
            <input
              type="password"
              autoComplete="new-password"
              value={newPassword}
              onChange={(event) => {
                setNewPassword(event.target.value);
                setPasswordError("");
                setPasswordMessage("");
              }}
              required
              minLength={8}
              maxLength={72}
            />
          </label>
          <label className="field">
            <span>Confirm new password</span>
            <input
              type="password"
              autoComplete="new-password"
              value={confirmPassword}
              onChange={(event) => {
                setConfirmPassword(event.target.value);
                setPasswordError("");
                setPasswordMessage("");
              }}
              required
              minLength={8}
              maxLength={72}
            />
          </label>
          <button className="button" type="submit" disabled={passwordPending}>
            {passwordPending ? "Updating…" : "Update password"}
          </button>
        </form>
      </div>

      <form className="card stack contact" onSubmit={saveProfile}>
        <h2>{user.profile ? "Contact profile" : "Create contact profile"}</h2>
        <p className="hint">Each account has at most one profile. Phone and bio can be cleared.</p>
        {profileError ? (
          <p className="banner error" role="alert">
            {profileError}
          </p>
        ) : null}
        {profileMessage ? (
          <p className="banner ok" role="status">
            {profileMessage}
          </p>
        ) : null}
        <label className="field">
          <span>Full name</span>
          <input
            value={fullName}
            onChange={(event) => {
              setFullName(event.target.value);
              setProfileError("");
              setProfileMessage("");
            }}
            required
            minLength={1}
            maxLength={80}
          />
        </label>
        <label className="field">
          <span>Phone</span>
          <input
            value={phone}
            onChange={(event) => {
              setPhone(event.target.value);
              setProfileError("");
              setProfileMessage("");
            }}
            maxLength={30}
          />
        </label>
        <label className="field">
          <span>Bio</span>
          <textarea
            value={bio}
            onChange={(event) => {
              setBio(event.target.value);
              setProfileError("");
              setProfileMessage("");
            }}
            maxLength={300}
            rows={3}
          />
        </label>
        <button className="button" type="submit" disabled={profilePending}>
          {profilePending ? "Saving…" : user.profile ? "Save profile" : "Create profile"}
        </button>
      </form>
    </section>
  );
}
