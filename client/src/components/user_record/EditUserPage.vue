<script setup lang="ts">
import TableOfContextDialog from '../shared/TableOfContextDialog.vue';
import EditorFieldLabel from '../shared/EditorFieldLabel.vue';
import TableOfContextTableSurface from '../shared/TableOfContextTableSurface.vue';
import { applicationIdentityName } from '../../services/branding';
import { useUnsavedChanges } from '../../composables/useUnsavedChanges';
import { computed, nextTick, onMounted, ref } from 'vue';
import InitialsAvatar from '../shared/InitialsAvatar.vue';
import EntityIcon from '../shared/EntityIcon.vue';
import TableOfContextPage from '../shared/TableOfContextPage.vue';
import TableOfContextIcon from '../shared/TableOfContextIcon.vue';
import AppSelect, { type AppSelectOption } from '../shared/AppSelect.vue';
import { listDomains, type Domain } from '../../services/domains';
import {
  DOMAIN_RESPONSIBILITY_DESCRIPTIONS,
  DOMAIN_RESPONSIBILITY_LABELS,
  getAuthProviders,
  updateUser,
  type User,
  type UserDomainResponsibility,
} from '../../services/auth';
import RoleBadge from './RoleBadge.vue';

type ResponsibilityRole = UserDomainResponsibility['role'];

interface ResponsibilityDraft {
  key: string;
  domain: { id: number; name: string };
  role: ResponsibilityRole;
  role_label: string;
  description: string;
}

const props = withDefaults(
  defineProps<{ user: User; canEditRole: boolean; canDisableAccount?: boolean }>(),
  { canDisableAccount: true },
);
const emit = defineEmits<{ saved: [user: User]; cancel: [] }>();
const username = ref(props.user.username);
const firstname = ref(props.user.firstname);
const lastname = ref(props.user.lastname);
const email = ref(props.user.email);
const domains = ref<Domain[]>([]);
const domainsLoaded = ref(false);
const domainsError = ref('');
const role = ref(props.user.role);
// Only administrators may save account access changes; ownership is preserved.
const accountStatus = ref(props.user.is_disabled ? 'disabled' : 'enabled');
const accountStatusOptions: AppSelectOption<'enabled' | 'disabled'>[] = [
  { value: 'enabled', label: 'Active' },
  { value: 'disabled', label: 'Disabled' },
];
const accountStatusHelpText = computed(() => {
  if (props.canEditRole && !props.canDisableAccount)
    return 'You cannot disable your own account. Disabled users cannot sign in.';
  if (!props.canEditRole)
    return 'Only administrators can change account status. Disabled users cannot sign in.';
  return 'Disabled users cannot sign in. Their content, ownership and responsibilities are preserved.';
});
const assignments = ref<ResponsibilityDraft[]>(
  props.user.roles_and_responsibilities.map((assignment) => ({
    key: `${assignment.domain.id}:${assignment.role}`,
    domain: assignment.domain,
    role: assignment.role,
    role_label: assignment.role_label,
    description: assignment.description,
  })),
);
const addRoleButton = ref<HTMLButtonElement | null>(null);
const dialogOpen = ref(false);
const newResponsibilityRole = ref<ResponsibilityRole | null>(null);
const newResponsibilityDomainId = ref<number | null>(null);
const assignmentError = ref('');
const assignmentStatus = ref('');
const domainOptions = computed<AppSelectOption<number | null>[]>(() =>
  domains.value.map((domain) => ({
    value: domain.id,
    label: domain.name,
    description: domain.description,
    entityType: 'data_domain' as const,
  })),
);
const responsibilityRoleOptions: AppSelectOption<ResponsibilityRole | null>[] = [
  { value: null, label: 'Select a role' },
  { value: 'steward', label: DOMAIN_RESPONSIBILITY_LABELS.steward },
  { value: 'lead_data_steward', label: DOMAIN_RESPONSIBILITY_LABELS.lead_data_steward },
  { value: 'data_domain_owner', label: DOMAIN_RESPONSIBILITY_LABELS.data_domain_owner },
];
const globalRoleOptions: AppSelectOption<User['role']>[] = [
  { value: 'guest', label: 'Guest' },
  { value: 'admin', label: 'Administrator' },
];
const duplicateResponsibility = computed(
  () =>
    newResponsibilityRole.value !== null &&
    newResponsibilityDomainId.value !== null &&
    assignments.value.some(
      (assignment) =>
        assignment.role === newResponsibilityRole.value &&
        assignment.domain.id === newResponsibilityDomainId.value,
    ),
);
const canAddResponsibility = computed(
  () =>
    props.canEditRole &&
    domainsLoaded.value &&
    newResponsibilityRole.value !== null &&
    newResponsibilityDomainId.value !== null &&
    !duplicateResponsibility.value,
);
const password = ref('');
// Credential controls stay unavailable until the server confirms local authentication is allowed.
const localPasswordEnabled = ref(false);
const confirmation = ref('');
// Keep credential errors beside the field that needs correction, separate from API failures.
const confirmationError = ref('');
const proofError = ref('');
const currentPassword = ref('');
const currentPasswordInput = ref<HTMLInputElement | null>(null);
const saving = ref(false);
const error = ref('');
const displayName = computed(
  () =>
    [firstname.value.trim(), lastname.value.trim()].filter(Boolean).join(' ') ||
    props.user.username,
);
const userName = computed(() => props.user.username);
const breadcrumbItems = computed(() => [
  { label: 'Home', href: '#discover' },
  { label: 'Users', href: '#users' },
  { label: userName.value, href: `#users/${props.user.id}` },
  { label: 'Edit' },
]);

async function save() {
  // Administrators recover accounts; other users must prove their current password.
  error.value = '';
  confirmationError.value = '';
  proofError.value = '';
  if (
    !username.value.trim() ||
    !firstname.value.trim() ||
    !lastname.value.trim() ||
    !email.value.trim()
  )
    return;
  if (password.value !== confirmation.value) {
    confirmationError.value = 'Passwords do not match.';
    return;
  }
  if (password.value && !props.canEditRole && !currentPassword.value) {
    proofError.value = 'Enter your current password to change a password.';
    currentPasswordInput.value?.focus();
    return;
  }
  saving.value = true;
  try {
    const updated = await updateUser(props.user.id, {
      username: username.value,
      firstname: firstname.value,
      lastname: lastname.value,
      email: email.value,
      ...(props.canEditRole
        ? { role: role.value, is_disabled: accountStatus.value === 'disabled' }
        : {}),
      ...(props.canEditRole
        ? {
            roles_and_responsibilities: assignments.value.map((assignment) => ({
              domain_id: assignment.domain.id,
              role: assignment.role,
            })),
          }
        : {}),
      ...(localPasswordEnabled.value && password.value
        ? {
            password: password.value,
            ...(!props.canEditRole ? { current_password: currentPassword.value } : {}),
          }
        : {}),
    });
    // Drop credential drafts as soon as the server confirms the update.
    password.value = '';
    confirmation.value = '';
    currentPassword.value = '';
    draftGuard.markSaved();
    emit('saved', updated);
  } catch (caught) {
    error.value = caught instanceof Error ? caught.message : 'Unable to save user.';
  } finally {
    saving.value = false;
  }
}

function openAddRoleDialog() {
  // Each assignment starts with an empty role and domain.
  assignmentError.value = '';
  newResponsibilityRole.value = null;
  newResponsibilityDomainId.value = null;
  dialogOpen.value = true;
}

function closeAddRoleDialog() {
  // Cancel only the picker, leaving staged profile changes intact.
  dialogOpen.value = false;
  assignmentError.value = '';
}

function addResponsibility() {
  assignmentError.value = '';
  if (!newResponsibilityRole.value || newResponsibilityDomainId.value === null) {
    assignmentError.value = 'Choose a role and a domain.';
    return;
  }
  if (duplicateResponsibility.value) {
    assignmentError.value = 'This responsibility is already assigned in that domain.';
    return;
  }
  const domain = domains.value.find(
    (candidate) => candidate.id === newResponsibilityDomainId.value,
  );
  if (!domain) {
    assignmentError.value = 'The selected domain is no longer available.';
    return;
  }
  const selectedRole = newResponsibilityRole.value;
  assignments.value.push({
    key: `${domain.id}:${selectedRole}`,
    domain: { id: domain.id, name: domain.name },
    role: selectedRole,
    role_label: DOMAIN_RESPONSIBILITY_LABELS[selectedRole],
    description: DOMAIN_RESPONSIBILITY_DESCRIPTIONS[selectedRole],
  });
  assignmentStatus.value = `${DOMAIN_RESPONSIBILITY_LABELS[selectedRole]} for ${domain.name} added. Save changes to apply it.`;
  closeAddRoleDialog();
  // Adding the first role removes the empty-state opener. The header action remains available.
  void nextTick(() => addRoleButton.value?.focus());
}

function removeResponsibility(assignment: ResponsibilityDraft) {
  if (assignment.role === 'data_domain_owner' && isProtectedOwner(assignment)) {
    assignmentError.value = `Transfer functional ownership of ${assignment.domain.name} before removing this responsibility.`;
    return;
  }
  assignments.value = assignments.value.filter((candidate) => candidate.key !== assignment.key);
  assignmentStatus.value = `${assignment.role_label} for ${assignment.domain.name} removed. Save changes to apply it.`;
  assignmentError.value = '';
}

function isProtectedOwner(assignment: ResponsibilityDraft): boolean {
  return (
    domains.value.find((domain) => domain.id === assignment.domain.id)?.functional_owner_id ===
    props.user.id
  );
}

onMounted(async () => {
  // Provider policy is independent of directory loading, so profile administration survives configuration errors.
  void getAuthProviders()
    .then((providers) => {
      localPasswordEnabled.value = providers.local === true;
    })
    .catch(() => {
      localPasswordEnabled.value = false;
    });
  try {
    domains.value = await listDomains();
    domainsLoaded.value = true;
  } catch (caught) {
    domainsError.value = caught instanceof Error ? caught.message : 'Unable to load data domains.';
  }
});
// These editors replace their overview in place; the parent link closes that workflow without saving.
function navigateBreadcrumb(destination: string, event: MouseEvent) {
  if (destination === window.location.hash) {
    event.preventDefault();
    void draftGuard.run(() => emit('cancel'));
  }
}
const draftGuard = useUnsavedChanges(
  () => ({
    firstname: firstname.value,
    lastname: lastname.value,
    email: email.value,
    role: role.value,
    status: accountStatus.value,
    assignments: assignments.value.map((item) => ({ role: item.role, domain: item.domain.id })),
    password: password.value,
    confirmation: confirmation.value,
    currentPassword: currentPassword.value,
  }),
  { ready: () => true, busy: () => saving.value },
);
</script>

<template>
  <TableOfContextPage
    hero-family="user"
    title-id="edit-title"
    aria-labelledby="edit-title"
    eyebrow="Edit user"
    :title="userName"
    :description="`Update the user's details and permissions in the ${applicationIdentityName}.`"
    :breadcrumbs="breadcrumbItems"
    @breadcrumb-navigate="navigateBreadcrumb"
  >
    <template #leading>
      <InitialsAvatar :name="userName" size="hero" class="entity-hero-icon" />
    </template>
    <template #default>
      <form :aria-busy="saving" @submit.prevent="save">
        <div class="user-edit-layout">
          <div class="user-edit-main editor-fields">
            <section class="user-edit-card" aria-labelledby="user-details-title">
              <header class="user-edit-card__header">
                <h2 id="user-details-title">Basic information</h2>
                <p>Manage the basic information for this user.</p>
              </header>
              <div class="glossary-form-grid">
                <div class="glossary-form-field">
                  <EditorFieldLabel
                    field="edit-firstname"
                    label="First name"
                    :value="firstname"
                    :limit="255"
                    required
                  />
                  <input
                    id="edit-firstname"
                    aria-describedby="edit-firstname-count"
                    v-model.trim="firstname"
                    class="glossary-form-control"
                    autocomplete="given-name"
                    maxlength="255"
                    required
                    :disabled="saving"
                  />
                </div>
                <div class="glossary-form-field">
                  <EditorFieldLabel
                    field="edit-lastname"
                    label="Last name"
                    :value="lastname"
                    :limit="255"
                    required
                  />
                  <input
                    id="edit-lastname"
                    aria-describedby="edit-lastname-count"
                    v-model.trim="lastname"
                    class="glossary-form-control"
                    autocomplete="family-name"
                    maxlength="255"
                    required
                    :disabled="saving"
                  />
                </div>
                <div class="glossary-form-field">
                  <EditorFieldLabel
                    field="edit-username"
                    label="Username"
                    :value="username"
                    :limit="255"
                    required
                  />
                  <input
                    id="edit-username"
                    aria-describedby="edit-username-count"
                    v-model.trim="username"
                    class="glossary-form-control"
                    autocomplete="username"
                    maxlength="255"
                    required
                    :disabled="saving"
                  />
                </div>
                <div class="glossary-form-field">
                  <EditorFieldLabel
                    field="edit-email"
                    label="Email"
                    :value="email"
                    :limit="255"
                    required
                  />
                  <input
                    id="edit-email"
                    aria-describedby="edit-email-count"
                    v-model.trim="email"
                    class="glossary-form-control"
                    type="email"
                    autocomplete="email"
                    maxlength="255"
                    required
                    :disabled="saving"
                  />
                </div>
              </div>
            </section>

            <section class="user-edit-card" aria-labelledby="table-of-context-access-title">
              <header class="user-edit-card__header">
                <h2 id="table-of-context-access-title">Table of Context access</h2>
                <p>Define the user's access to the {{ applicationIdentityName }}.</p>
              </header>
              <div class="glossary-form-field">
                <AppSelect
                  id="edit-role"
                  v-model="role"
                  label="Platform role"
                  :options="globalRoleOptions"
                  :disabled="saving || !canEditRole"
                  helper-text="Controls platform-level access. Domain-specific responsibilities are managed separately."
                />
              </div>
            </section>

            <section class="user-edit-card" aria-labelledby="account-settings-title">
              <header class="user-edit-card__header">
                <h2 id="account-settings-title">Account settings</h2>
                <p v-if="localPasswordEnabled">
                  <template v-if="canEditRole"
                    >As an administrator, enter and confirm a new password to reset this local
                    account. </template
                  >Leave password fields blank to keep the current password.
                </p>
              </header>
              <div v-if="localPasswordEnabled" class="glossary-form-grid">
                <!-- Only self-service changes require the existing password. -->
                <div
                  v-if="password && !canEditRole"
                  class="glossary-form-field glossary-form-field--full"
                >
                  <label for="edit-current-password"
                    >Your current password <span aria-hidden="true">*</span></label
                  >
                  <div class="form-control-with-icon">
                    <TableOfContextIcon name="lock" />
                    <input
                      id="edit-current-password"
                      ref="currentPasswordInput"
                      v-model="currentPassword"
                      name="current_password"
                      type="password"
                      autocomplete="current-password"
                      :aria-describedby="
                        proofError ? 'edit-current-password-error' : 'edit-current-password-help'
                      "
                      :aria-invalid="proofError ? 'true' : undefined"
                      @input="proofError = ''"
                      required
                      :disabled="saving"
                    />
                  </div>
                  <p
                    v-if="proofError"
                    id="edit-current-password-error"
                    class="editor-field-error"
                    role="alert"
                  >
                    {{ proofError }}
                  </p>
                  <p v-else id="edit-current-password-help" class="editor-field-help">
                    Confirm your own password to authorize this password change.
                  </p>
                </div>
                <div class="glossary-form-field">
                  <EditorFieldLabel field="edit-password" label="New password" />
                  <div class="form-control-with-icon">
                    <TableOfContextIcon name="lock" />
                    <input
                      id="edit-password"
                      v-model="password"
                      @input="
                        confirmationError = '';
                        proofError = '';
                      "
                      type="password"
                      autocomplete="new-password"
                      :disabled="saving"
                    />
                  </div>
                </div>
                <div class="glossary-form-field">
                  <label for="edit-confirmation">Confirm new password</label>
                  <div class="form-control-with-icon">
                    <TableOfContextIcon name="lock" />
                    <input
                      id="edit-confirmation"
                      :aria-required="!!password"
                      v-model="confirmation"
                      :aria-invalid="confirmationError ? 'true' : undefined"
                      :aria-describedby="confirmationError ? 'edit-confirmation-error' : undefined"
                      @input="confirmationError = ''"
                      type="password"
                      autocomplete="new-password"
                      :disabled="saving"
                    />
                  </div>
                  <p
                    v-if="confirmationError"
                    id="edit-confirmation-error"
                    class="editor-field-error"
                    role="alert"
                  >
                    {{ confirmationError }}
                  </p>
                </div>
              </div>
              <div class="glossary-form-field account-status-field">
                <AppSelect
                  id="edit-account-status"
                  v-model="accountStatus"
                  label="Account status"
                  :options="accountStatusOptions"
                  :disabled="saving || !canEditRole || !canDisableAccount"
                  :helper-text="accountStatusHelpText"
                />
              </div>
            </section>
          </div>

          <aside class="user-edit-sidebar" aria-label="User summary and responsibilities">
            <section class="user-information-card" aria-labelledby="user-information-title">
              <header class="user-information-card__header">
                <h2 id="user-information-title">User summary</h2>
                <span>ID: USR-{{ String(props.user.id).padStart(4, '0') }}</span>
              </header>
              <!-- Keep the summary focused on the identity and role being edited. -->
              <ul class="user-information-list">
                <li>
                  <TableOfContextIcon name="user" />
                  <span>Full name</span>
                  <strong>{{ displayName }}</strong>
                </li>
                <li>
                  <TableOfContextIcon name="mail" />
                  <span>Email</span>
                  <strong>{{ email }}</strong>
                </li>
                <li>
                  <TableOfContextIcon name="users" />
                  <span>Platform role</span>
                  <RoleBadge :role="role" />
                </li>
              </ul>
            </section>

            <section
              class="user-edit-card responsibilities-card"
              aria-labelledby="responsibilities-title"
            >
              <header class="responsibilities-header">
                <div>
                  <h2 id="responsibilities-title">Roles and responsibilities</h2>
                  <p>
                    Assign domain-specific roles to this user. A user can have different roles in
                    different domains.
                  </p>
                </div>
                <button
                  ref="addRoleButton"
                  class="responsibility-add-button"
                  type="button"
                  :disabled="saving || !canEditRole || !domainsLoaded"
                  @click="openAddRoleDialog"
                >
                  <TableOfContextIcon name="plus" />
                  Add role
                </button>
              </header>
              <p v-if="domainsError" class="user-edit-error" role="alert">{{ domainsError }}</p>
              <p v-if="assignmentError && !dialogOpen" class="user-edit-error" role="alert">
                {{ assignmentError }}
              </p>
              <p v-if="assignmentStatus" class="responsibility-status" role="status">
                {{ assignmentStatus }}
              </p>
              <p
                v-if="!domainsLoaded && !domainsError"
                class="responsibilities-loading"
                role="status"
              >
                Loading domains...
              </p>
              <TableOfContextTableSurface
                v-if="assignments.length"
                class="responsibilities-table-wrap"
                label="Assigned roles and responsibilities"
                compact
                table-class="responsibilities-table"
              >
                <thead>
                  <tr>
                    <th scope="col">Domain</th>
                    <th scope="col">Role</th>
                    <th scope="col">Description</th>
                    <th scope="col" class="actions-column">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="assignment in assignments" :key="assignment.key">
                    <td>
                      <div class="domain-cell">
                        <span class="domain-icon" aria-hidden="true">
                          <EntityIcon entity-type="data_domain" size="sm" />
                        </span>
                        <span>{{ assignment.domain.name }}</span>
                      </div>
                    </td>
                    <td>
                      <span class="responsibility-badge">{{ assignment.role_label }}</span>
                    </td>
                    <td>{{ assignment.description }}</td>
                    <td class="actions-column">
                      <button
                        class="responsibility-remove-button"
                        type="button"
                        :aria-label="`Remove ${assignment.role_label} responsibility for ${assignment.domain.name}`"
                        :disabled="
                          saving ||
                          (assignment.role === 'data_domain_owner' &&
                            (!domainsLoaded || isProtectedOwner(assignment)))
                        "
                        :title="
                          assignment.role === 'data_domain_owner' && isProtectedOwner(assignment)
                            ? 'Transfer functional ownership before removing this responsibility'
                            : undefined
                        "
                        @click="removeResponsibility(assignment)"
                      >
                        <TableOfContextIcon name="trash" />
                      </button>
                    </td>
                  </tr>
                </tbody>
              </TableOfContextTableSurface>
              <div v-else class="responsibilities-empty">
                <strong>No domain roles assigned</strong>
                <p>Add a role to assign domain-specific responsibilities to this user.</p>
                <button
                  class="responsibility-add-button"
                  type="button"
                  :disabled="saving || !canEditRole || !domainsLoaded"
                  @click="openAddRoleDialog"
                >
                  Add role
                </button>
              </div>
            </section>
          </aside>
        </div>

        <p v-if="error" class="user-edit-error" role="alert">{{ error }}</p>
        <div class="form-actions">
          <button
            type="button"
            class="cancel"
            :disabled="saving"
            @click="draftGuard.run(() => emit('cancel'))"
          >
            Cancel
          </button>
          <button
            type="submit"
            class="save-button"
            :disabled="
              saving || !username.trim() || !firstname.trim() || !lastname.trim() || !email.trim()
            "
          >
            {{ saving ? 'Saving...' : 'Save changes' }}
            <TableOfContextIcon v-if="!saving" name="arrow" />
          </button>
        </div>
      </form>

      <TableOfContextDialog
        v-if="dialogOpen"
        title="Add role and responsibility"
        description="Assign a domain-specific responsibility to this user."
        initial-focus-id="new-responsibility-role"
        ignore-backdrop
        class="editor-fields"
        @close="closeAddRoleDialog"
      >
        <div class="role-dialog__user">
          <InitialsAvatar :name="displayName" />
          <div>
            <strong>{{ displayName }}</strong>
            <span>{{ email }}</span>
          </div>
        </div>
        <div class="glossary-form-field">
          <AppSelect
            id="new-responsibility-role"
            v-model="newResponsibilityRole"
            label="Role"
            :options="responsibilityRoleOptions"
          />
        </div>
        <div class="glossary-form-field">
          <AppSelect
            id="new-responsibility-domain"
            v-model="newResponsibilityDomainId"
            label="Domain"
            :options="domainOptions"
            :searchable="true"
            search-placeholder="Search domains..."
            :disabled="!domainsLoaded"
          />
        </div>
        <p v-if="duplicateResponsibility" class="tag-error" role="alert">
          This responsibility is already assigned in that domain.
        </p>
        <p v-else-if="assignmentError && dialogOpen" class="tag-error" role="alert">
          {{ assignmentError }}
        </p>
        <template #footer>
          <button class="tag-button" type="button" @click="closeAddRoleDialog">Cancel</button>
          <button
            class="tag-button tag-button--primary"
            type="button"
            :disabled="!canAddResponsibility"
            @click="addResponsibility"
          >
            Add role
          </button>
        </template>
      </TableOfContextDialog>
    </template>
  </TableOfContextPage>
</template>

<style scoped src="../shared/editor-fields.css"></style>
<style scoped>
.account-status-field {
  margin-top: var(--space-4);
}

.user-edit-layout {
  display: grid;
  grid-template-columns: minmax(0, 1.15fr) minmax(380px, 0.95fr);
  align-items: start;
  gap: var(--space-5);
}
.user-edit-main {
  display: grid;
  min-width: 0;
  gap: var(--space-4);
}
.user-edit-card,
.user-information-card,
.related-links-card {
  min-width: 0;
  padding: var(--space-5);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-card);
  background: var(--bg-surface);
}
.user-edit-card__header {
  margin-bottom: var(--space-5);
}
.user-edit-card__header h2,
.user-information-card h2 {
  margin: 0;
  color: var(--fg-primary);
  font-size: var(--font-size-card-title);
  line-height: 1.35;
  font-weight: var(--font-weight-semibold);
}
.user-edit-card__header p {
  margin-top: var(--space-1);
  color: var(--fg-secondary);
  font-size: var(--font-size-small);
}
.form-control-with-icon:has(input[aria-invalid='true']) {
  border-color: var(--status-danger);
}
.form-control-with-icon:focus-within {
  border-color: var(--focus-ring);
  outline: var(--focus-width) solid var(--focus-ring);
  outline-offset: var(--focus-offset);
}
.glossary-form-control:disabled {
  color: var(--fg-secondary);
}
.password-section {
  margin-top: var(--space-6);
  padding-top: var(--space-5);
  border-top: 1px solid var(--border-subtle);
}
.password-section__heading {
  margin-bottom: var(--space-4);
}
.password-section__heading h2 {
  margin: 0;
  color: var(--fg-primary);
  font-size: var(--font-size-body);
  line-height: 1.4;
  font-weight: 700;
}
.password-section__heading p {
  margin-top: var(--space-1);
  color: var(--fg-secondary);
  font-size: var(--font-size-caption);
}
.form-control-with-icon {
  box-sizing: border-box;
  display: flex;
  min-width: 0;
  min-height: var(--form-control-height);
  align-items: center;
  gap: var(--space-2);
  padding-inline: var(--space-3);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-md);
  background: var(--bg-surface);
  color: var(--fg-secondary);
}
.form-control-with-icon :deep(.icon) {
  width: 18px;
  height: 18px;
}
.form-control-with-icon input {
  width: 100%;
  min-width: 0;
  align-self: stretch;
  padding: 0;
  border: 0;
  outline: 0;
  background: transparent;
  color: var(--fg-primary);
  font: inherit;
  font-size: var(--font-size-control);
}
.form-actions {
  display: flex;
  justify-content: flex-end;
  gap: var(--space-3);
  margin-top: var(--space-6);
  padding-top: var(--space-4);
  border-top: 1px solid var(--border-subtle);
}
.form-actions button {
  display: inline-flex;
  min-height: var(--form-control-height);
  align-items: center;
  justify-content: center;
  gap: var(--space-2);
  padding-inline: var(--space-4);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-md);
  background: var(--bg-surface);
  color: var(--fg-primary);
  font-size: var(--font-size-small);
  font-weight: 600;
}
.form-actions .cancel:hover:not(:disabled) {
  border-color: var(--focus-ring);
  background: var(--bg-subtle);
}
.form-actions .save-button {
  border-color: transparent;
  background: var(--action-bg);
  color: var(--action-text);
}
.form-actions .save-button:hover:not(:disabled) {
  background: var(--action-bg-hover);
}
.form-actions .save-button :deep(.icon) {
  width: 18px;
  height: 18px;
}
.user-edit-error {
  margin-top: var(--space-4);
  color: var(--status-danger);
  font-size: var(--font-size-small);
  overflow-wrap: anywhere;
}

.user-edit-sidebar {
  display: grid;
  gap: var(--space-4);
}
.user-information-card h2,
.related-links-card h2 {
  margin-bottom: var(--space-3);
}
.user-information-card__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-3);
  margin-bottom: var(--space-3);
}
.user-information-card__header h2 {
  margin: 0;
}
.user-information-card__header > span {
  color: var(--fg-secondary);
  font-size: var(--font-size-caption);
}
.user-information-list {
  display: grid;
  gap: var(--space-2);
  padding: 0;
  margin: 0;
  list-style: none;
}
.user-information-list li {
  display: grid;
  min-height: 36px;
  grid-template-columns: 20px minmax(0, 1fr) auto;
  align-items: center;
  gap: var(--space-2);
  color: var(--fg-secondary);
  font-size: var(--font-size-caption);
}
.user-information-list li > :deep(.icon) {
  width: 18px;
  height: 18px;
  color: var(--link-color);
}
.user-information-list strong {
  max-width: 12rem;
  overflow: hidden;
  color: var(--fg-primary);
  font-size: var(--font-size-caption);
  font-weight: 500;
  text-align: right;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.user-role-badge {
  display: inline-flex;
  min-height: 26px;
  align-items: center;
  padding-inline: var(--space-2);
  border-radius: var(--radius-pill);
  background: var(--bg-subtle);
  color: var(--link-hover);
  font-size: var(--font-size-badge);
  font-weight: 600;
}
.responsibilities-card {
  padding: var(--space-4);
}
.responsibilities-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--space-3);
  margin-bottom: var(--space-4);
}
.responsibilities-header h2 {
  margin: 0;
  color: var(--fg-primary);
  font-size: var(--font-size-card-title);
  line-height: 1.35;
}
.responsibilities-header p {
  max-width: 36rem;
  margin-top: var(--space-1);
  color: var(--fg-secondary);
  font-size: var(--font-size-caption);
  line-height: 1.45;
}
.responsibility-add-button,
.responsibility-remove-button {
  display: inline-flex;
  min-height: 38px;
  align-items: center;
  justify-content: center;
  gap: var(--space-2);
  padding-inline: var(--space-3);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-md);
  background: var(--bg-surface);
  color: var(--fg-primary);
  font: inherit;
  font-size: var(--font-size-caption);
  font-weight: 600;
  cursor: pointer;
}
.responsibility-add-button:hover:not(:disabled) {
  border-color: var(--focus-ring);
  background: var(--bg-subtle);
}
.responsibility-add-button:disabled,
.responsibility-remove-button:disabled {
  cursor: not-allowed;
  opacity: var(--disabled-opacity);
}
.responsibility-add-button :deep(.icon),
.responsibility-remove-button :deep(.icon) {
  width: 16px;
  height: 16px;
}
.responsibilities-loading,
.responsibility-status {
  margin: 0 0 var(--space-3);
  color: var(--fg-secondary);
  font-size: var(--font-size-caption);
}
.responsibility-status {
  color: var(--status-success);
}
.responsibilities-table-wrap :deep(table) {
  min-width: 520px;
  table-layout: auto;
}
.responsibilities-table-wrap th {
  white-space: nowrap;
}
.responsibilities-table-wrap td {
  color: var(--fg-secondary);
}
.domain-cell {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  color: var(--fg-primary);
  font-weight: 600;
}
.domain-icon {
  display: grid;
  width: 28px;
  height: 28px;
  flex: 0 0 28px;
  place-items: center;
  border-radius: var(--radius-sm);
  background: var(--bg-subtle);
  color: var(--link-color);
}
.domain-icon :deep(.icon) {
  width: 16px;
  height: 16px;
}
.responsibility-badge {
  display: inline-flex;
  min-height: 25px;
  align-items: center;
  padding-inline: var(--space-2);
  border-radius: var(--radius-pill);
  background: var(--bg-subtle);
  color: var(--link-hover);
  font-size: var(--font-size-badge);
  font-weight: var(--font-weight-semibold);
  white-space: nowrap;
}
.actions-column {
  width: 48px;
  text-align: center;
}
.responsibility-remove-button {
  min-width: 34px;
  min-height: 34px;
  padding: var(--space-1);
  border-color: transparent;
  color: var(--status-danger);
}
.responsibility-remove-button:hover:not(:disabled) {
  background: var(--bg-subtle);
  color: var(--status-danger);
}
.responsibilities-empty {
  padding: var(--space-5) var(--space-3);
  border: 1px dashed var(--border-default);
  border-radius: var(--radius-md);
  color: var(--fg-secondary);
  text-align: center;
}
.responsibilities-empty strong {
  color: var(--fg-primary);
}
.responsibilities-empty p {
  margin: var(--space-1) 0 var(--space-3);
  font-size: var(--font-size-caption);
}
.role-dialog__user {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  padding: var(--space-3);
  border-radius: var(--radius-md);
  background: var(--bg-subtle);
}
.role-dialog__user > div:last-child {
  display: grid;
  min-width: 0;
  gap: var(--space-1);
}
.role-dialog__user strong,
.role-dialog__user span {
  overflow-wrap: anywhere;
}
.role-dialog__user span {
  color: var(--fg-secondary);
  font-size: var(--font-size-caption);
}
@media (max-width: 1100px) {
  .user-edit-layout {
    grid-template-columns: minmax(0, 1fr);
  }
  .user-edit-sidebar {
    grid-template-columns: minmax(0, 1fr);
  }
}

@media (max-width: 700px) {
  .user-edit-card,
  .user-information-card {
    padding: var(--space-4);
  }
  .user-edit-sidebar {
    grid-template-columns: minmax(0, 1fr);
  }
  .responsibilities-header {
    flex-direction: column;
  }
  .responsibility-add-button {
    align-self: flex-start;
  }
  .form-actions {
    flex-wrap: wrap;
  }
  .form-actions button {
    flex: 1 1 140px;
  }
}

@media (prefers-reduced-motion: reduce) {
  *,
  *::before,
  *::after {
    transition-duration: 0.01ms !important;
  }
}
</style>
