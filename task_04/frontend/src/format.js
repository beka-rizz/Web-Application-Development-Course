export function formatWhen(value) {
  if (!value) return "—";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return new Intl.DateTimeFormat("en-GB", {
    day: "numeric",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    timeZoneName: "short",
  }).format(date);
}

export function formatError(error) {
  if (!error) return "";
  if (error.details?.length) {
    return error.details
      .map((item) =>
        item.field && item.field !== "body" ? `${item.field}: ${item.message}` : item.message,
      )
      .join(" ");
  }
  return error.message || "Something went wrong.";
}
