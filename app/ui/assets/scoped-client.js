export const exact = (value, keys) => value && typeof value === "object" &&
  !Array.isArray(value) && Object.keys(value).length === keys.length &&
  keys.every(key => Object.hasOwn(value, key));
export const spaceId = value => typeof value === "string" && /^[a-z][a-z0-9_-]{0,63}$/.test(value);
