// Runs under vitest or bun test (same API — swap the import for "bun:test" under Bun).
import { describe, expect, it } from "vitest";
import { completeEmailDomains, isValidEmail, suggestEmail } from "./email";

describe("isValidEmail", () => {
  it("accepts ordinary addresses", () => {
    expect(isValidEmail("name@gmail.com")).toBe(true);
    expect(isValidEmail(" Name.Surname+tag@Example.co.uk ")).toBe(true);
  });
  it("rejects addresses whose TLD doesn't exist", () => {
    expect(isValidEmail("name@gmail.comr")).toBe(false);
    expect(isValidEmail("name@btinternet.vom")).toBe(false);
  });
  it("rejects malformed addresses", () => {
    expect(isValidEmail("name@")).toBe(false);
    expect(isValidEmail("name@@gmail.com")).toBe(false);
    expect(isValidEmail("name@gmail")).toBe(false);
    expect(isValidEmail("")).toBe(false);
  });
});

describe("suggestEmail", () => {
  it.each([
    ["name@gimail.com", "name@gmail.com"],
    ["name@gmial.com", "name@gmail.com"],
    ["name@gmail.comr", "name@gmail.com"],
    ["name@gmail.co", "name@gmail.com"],
    ["name@gmail,com", "name@gmail.com"],
    ["name@libero.comit", "name@libero.it"],
    ["name@btinternet.vom", "name@btinternet.com"],
    ["name@mycompany.vom", "name@mycompany.com"],
  ])("%s → %s", (typed, expected) => {
    expect(suggestEmail(typed)).toBe(expected);
  });
  it("leaves correct and plausible addresses alone", () => {
    expect(suggestEmail("name@gmail.com")).toBeNull();
    expect(suggestEmail("name@hotmail.be")).toBeNull();
    expect(suggestEmail("name@mycompany.com")).toBeNull();
  });
});

describe("completeEmailDomains", () => {
  it("offers nothing before the @, or once a known domain is complete", () => {
    expect(completeEmailDomains("name")).toEqual([]);
    expect(completeEmailDomains("name@gmail.com")).toEqual([]);
  });
  it("offers the market's favourites right after the @", () => {
    expect(completeEmailDomains("name@", "en")[0]).toBe("name@gmail.com");
    expect(completeEmailDomains("name@", "it")).toContain("name@libero.it");
    expect(completeEmailDomains("name@", "en-GB")).toContain("name@hotmail.co.uk");
  });
  it("narrows as the domain is typed, typos included", () => {
    expect(completeEmailDomains("name@hotm", "en")[0]).toBe("name@hotmail.com");
    expect(completeEmailDomains("name@hotmial", "en")[0]).toBe("name@hotmail.com");
  });
  it("caps the list at five", () => {
    expect(completeEmailDomains("name@", "en").length).toBeLessThanOrEqual(5);
  });
});
