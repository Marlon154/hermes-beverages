/**
 * The Beverages page for the Hermes Webapp and Hermes Desktop.
 *
 * Hermes loads this file as it is, without a build step: plain ESM, no JSX, and only the three imports
 * below exist. All data comes from dashboard/plugin_api.py through ctx.rest.
 */

import {
  Button,
  ConfirmDialog,
  EmptyState,
  ErrorState,
  host,
  Input,
  Loader,
  PALETTE_AREA,
  queryClient,
  ROUTES_AREA,
  SearchField,
  SIDEBAR_NAV_AREA,
  Textarea,
  usePluginI18n,
  useQuery,
  useValue
} from '@hermes/plugin-sdk'
import { createElement as h, Fragment, useEffect, useRef, useState } from 'react'

const ID = 'beverages'
const PATH = '/beverages'
const TYPES = ['wine', 'sparkling', 'beer', 'spirit', 'liqueur', 'non_alcoholic', 'other']
const STOCKS = ['in_stock', 'empty', 'all']
const REFRESH_MS = 60_000
const STAY_MS = 5_000

/** The plugin context, set once in register(). */
let hermes

// --- Texts ---------------------------------------------------------------------------------------

const en = {
  locale: 'en-GB',
  decimal: '.',
  title: 'Beverages',
  search: 'Search',
  add: 'Add',
  back: 'Back',
  cancel: 'Cancel',
  save: 'Save',
  edit: 'Edit',
  remove: 'Delete',
  retry: 'Try again',
  optional: 'optional',
  loadFailed: 'The bottles could not be loaded',
  refreshFailed: reason => `This may be out of date: ${reason}`,
  empty: 'No bottles yet',
  emptyHint: 'Tell your agent what you have at home, or add it here.',
  noStock: 'Nothing in stock',
  noStockHint: 'All entries have the count 0. Choose “Empty” to see them.',
  noMatch: 'No matches',
  type_wine: 'Wine',
  type_sparkling: 'Sparkling wine',
  type_beer: 'Beer',
  type_spirit: 'Spirits',
  type_liqueur: 'Liqueur',
  type_non_alcoholic: 'Alcohol-free',
  type_other: 'Other',
  type_all: 'All types',
  stock: 'Stock',
  stock_in_stock: 'In stock',
  stock_empty: 'Empty',
  stock_all: 'In stock and empty',
  bottles: count => (count === 1 ? 'bottle' : 'bottles'),
  value: 'Total value',
  withoutPrice: (count, shown) => (count === 1 ? '1 bottle has no price' : `${shown} bottles have no price`),
  each: price => `${price} each`,
  takeOne: name => `Take out one ${name}`,
  addOne: name => `Add one ${name}`,
  newItem: 'New bottle',
  editItem: 'Edit bottle',
  field_name: 'Name',
  field_type: 'Type',
  field_quantity: 'Number of bottles',
  field_producer: 'Producer',
  field_vintage: 'Vintage',
  field_grape: 'Grape',
  field_volume_ml: 'Size in ml',
  field_price: 'Price per bottle',
  field_currency: 'Currency',
  field_notes: 'Notes',
  size: 'Size',
  added: 'Added',
  changed: 'Last changed',
  saved: (name, count) => `${name}: ${count} in stock`,
  kept: (name, count, fields) =>
    `${name} was already there: ${count} in stock. These details were not changed: ${fields}.`,
  deleteTitle: name => `Delete “${name}”?`,
  deleteText: 'The entry and its details are deleted for good. To keep them, set the count to 0 instead.',
  error_required: ({ field }) => `${field} is missing.`,
  error_unknown_field: ({ field }) => `Unknown field: ${field}.`,
  error_not_text: ({ field }) => `${field} must be text.`,
  error_too_long: ({ field, max }) => `${field} is longer than ${max} characters.`,
  error_bad_type: 'This type does not exist.',
  error_bad_stock: 'This filter does not exist.',
  error_bad_quantity: ({ max }) => `The number of bottles must be a whole number from 0 to ${max}.`,
  error_bad_change: 'The number of bottles must be a whole number of at least 1.',
  error_bad_vintage: ({ min, max }) => `The vintage must be a year from ${min} to ${max}.`,
  error_bad_volume: 'The size must be a whole number of millilitres, such as 750.',
  error_bad_price: 'This is not a valid price. Use a form like 9.50.',
  error_bad_currency: 'The currency must have three letters, such as EUR.',
  error_nothing_to_change: 'Nothing was changed.',
  error_not_found: 'This entry does not exist any more.',
  error_already_exists: ({ name }) => `You already have this bottle: ${name}.`,
  error_not_enough: ({ left }) => (left === 1 ? 'There is only 1 left.' : `There are only ${left} left.`),
  error_none_left: 'There are none left.',
  error_bad_request: 'The request was not valid.',
  error_failed: 'The inventory could not be read or saved.',
  error_connection: 'Hermes did not answer as expected. Check the connection and try again.'
}

const de = {
  locale: 'de-DE',
  decimal: ',',
  title: 'Getränke',
  search: 'Suchen',
  add: 'Hinzufügen',
  back: 'Zurück',
  cancel: 'Abbrechen',
  save: 'Speichern',
  edit: 'Bearbeiten',
  remove: 'Löschen',
  retry: 'Noch einmal versuchen',
  optional: 'optional',
  loadFailed: 'Die Flaschen konnten nicht geladen werden',
  refreshFailed: reason => `Diese Anzeige ist vielleicht veraltet: ${reason}`,
  empty: 'Noch keine Flaschen',
  emptyHint: 'Sag deinem Agenten, was du zu Hause hast, oder trage es hier ein.',
  noStock: 'Nichts auf Vorrat',
  noStockHint: 'Alle Einträge haben die Anzahl 0. Wähle „Leer“, um sie zu sehen.',
  noMatch: 'Keine Treffer',
  type_wine: 'Wein',
  type_sparkling: 'Schaumwein',
  type_beer: 'Bier',
  type_spirit: 'Spirituosen',
  type_liqueur: 'Likör',
  type_non_alcoholic: 'Alkoholfrei',
  type_other: 'Sonstiges',
  type_all: 'Alle Arten',
  stock: 'Vorrat',
  stock_in_stock: 'Vorrätig',
  stock_empty: 'Leer',
  stock_all: 'Vorrätig und leer',
  bottles: count => (count === 1 ? 'Flasche' : 'Flaschen'),
  value: 'Gesamtwert',
  withoutPrice: (count, shown) => (count === 1 ? '1 Flasche hat keinen Preis' : `${shown} Flaschen haben keinen Preis`),
  each: price => `je ${price}`,
  takeOne: name => `Eine Flasche ${name} entnehmen`,
  addOne: name => `Eine Flasche ${name} hinzufügen`,
  newItem: 'Neue Flasche',
  editItem: 'Flasche bearbeiten',
  field_name: 'Name',
  field_type: 'Art',
  field_quantity: 'Anzahl Flaschen',
  field_producer: 'Hersteller',
  field_vintage: 'Jahrgang',
  field_grape: 'Rebsorte',
  field_volume_ml: 'Größe in ml',
  field_price: 'Preis pro Flasche',
  field_currency: 'Währung',
  field_notes: 'Notizen',
  size: 'Größe',
  added: 'Hinzugefügt',
  changed: 'Zuletzt geändert',
  saved: (name, count) => `${name}: ${count} vorrätig`,
  kept: (name, count, fields) =>
    `${name} war schon da: ${count} vorrätig. Diese Angaben wurden nicht geändert: ${fields}.`,
  deleteTitle: name => `„${name}“ löschen?`,
  deleteText: 'Der Eintrag und seine Angaben werden endgültig gelöscht. Setze die Anzahl auf 0, um sie zu behalten.',
  error_required: ({ field }) => `${field} fehlt.`,
  error_unknown_field: ({ field }) => `Unbekanntes Feld: ${field}.`,
  error_not_text: ({ field }) => `${field} muss ein Text sein.`,
  error_too_long: ({ field, max }) => `${field} ist länger als ${max} Zeichen.`,
  error_bad_type: 'Diese Art gibt es nicht.',
  error_bad_stock: 'Diesen Filter gibt es nicht.',
  error_bad_quantity: ({ max }) => `Die Anzahl muss eine ganze Zahl von 0 bis ${max} sein.`,
  error_bad_change: 'Die Anzahl muss eine ganze Zahl ab 1 sein.',
  error_bad_vintage: ({ min, max }) => `Der Jahrgang muss ein Jahr von ${min} bis ${max} sein.`,
  error_bad_volume: 'Die Größe muss eine ganze Zahl in Millilitern sein, zum Beispiel 750.',
  error_bad_price: 'Das ist kein gültiger Preis. Schreibe ihn wie 9,50.',
  error_bad_currency: 'Die Währung muss drei Buchstaben haben, zum Beispiel EUR.',
  error_nothing_to_change: 'Es wurde nichts geändert.',
  error_not_found: 'Diesen Eintrag gibt es nicht mehr.',
  error_already_exists: ({ name }) => `Diese Flasche gibt es schon: ${name}.`,
  error_not_enough: ({ left }) => (left === 1 ? 'Es ist nur noch 1 da.' : `Es sind nur noch ${left} da.`),
  error_none_left: 'Es ist keine mehr da.',
  error_bad_request: 'Die Anfrage war ungültig.',
  error_failed: 'Der Bestand konnte nicht gelesen oder gespeichert werden.',
  error_connection: 'Hermes hat nicht wie erwartet geantwortet. Prüfe die Verbindung und versuche es noch einmal.'
}

// --- Helpers -------------------------------------------------------------------------------------

/** What went wrong, in the page's language. The API sends a code; Hermes puts it into a longer text. */
function reason(t, error) {
  const text = error instanceof Error ? error.message : String(error)
  let detail
  try {
    detail = JSON.parse(text.slice(text.indexOf('{'), text.lastIndexOf('}') + 1)).detail
  } catch {
    // Not from the API: no connection, a timeout, or a proxy's error page.
  }
  if (!detail?.code) {
    return `${t('error_connection')} (${text.slice(0, 200)})`
  }
  const values = { ...detail.values }
  if (`field_${values.field}` in en) {
    values.field = t(`field_${values.field}`)
  }
  return `error_${detail.code}` in en ? t(`error_${detail.code}`, values) : detail.message
}

const number = (value, t) => new Intl.NumberFormat(t('locale')).format(value)

const money = (cents, currency, t) =>
  new Intl.NumberFormat(t('locale'), { style: 'currency', currency }).format(cents / 100)

const price = (item, t) => (item.price_cents === null ? '' : money(item.price_cents, item.currency, t))

const size = (item, t) => (item.volume_ml ? `${number(item.volume_ml / 1000, t)} l` : '')

const day = (iso, t) => new Date(iso).toLocaleDateString(t('locale'), { dateStyle: 'medium' })

const fullName = item => [item.name, item.vintage].filter(Boolean).join(' ')

/**
 * Whose bottles these are: the connection and profile that ctx.rest talks to. It is part of every query
 * key, so that one profile never sees the bottles of another.
 */
function currentScope() {
  const { connectionId, profile, focusedSessionOwner } = host.state
  const owner = focusedSessionOwner.get()
  return [connectionId.get(), profile.get(), owner?.connectionId, owner?.profile].join('/')
}

function useScope() {
  useValue(host.state.connectionId)
  useValue(host.state.profile)
  useValue(host.state.focusedSessionOwner)
  return currentScope()
}

function useApi(scope, path) {
  return useQuery({
    queryKey: [ID, scope, path],
    queryFn: () => hermes.rest(path),
    staleTime: 0,
    refetchInterval: REFRESH_MS, // bottles logged by chat appear by themselves
    refetchOnWindowFocus: true,
    // Keeps the list in place while searching, but never shows the bottles of another profile.
    placeholderData: (previous, query) => (query?.queryKey[1] === scope ? previous : undefined)
  })
}

const refresh = () => queryClient.invalidateQueries({ queryKey: [ID] })

/** Puts a changed entry into everything already loaded, or takes a deleted one out, so no old count is shown. */
async function show(scope, id, changed) {
  // An answer that is still on its way is older than this change.
  await queryClient.cancelQueries({ queryKey: [ID, scope] })
  queryClient.setQueriesData({ queryKey: [ID, scope] }, data => {
    if (data?.items) {
      return { ...data, items: data.items.flatMap(item => (item.id === id ? (changed ?? []) : item)) }
    }
    return changed && data?.id === id ? changed : data
  })
}

/** Runs one action at a time and keeps its error for display. */
function useAction(t) {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const run = async action => {
    setBusy(true)
    setError('')
    try {
      await action()
    } catch (cause) {
      setError(reason(t, cause))
    } finally {
      setBusy(false)
    }
  }
  return { busy, error, run }
}

// --- Small components ----------------------------------------------------------------------------

function Field({ label, hint, wide, children }) {
  return h('label', { className: wide ? 'bv-field bv-wide' : 'bv-field' },
    h('span', null, label, hint && h('em', null, ` ${hint}`)), children)
}

const Choice = ({ value, onChange, options, ...props }) =>
  h('select', { ...props, className: 'bv-select', value, onChange: event => onChange(event.target.value) },
    options.map(([id, label]) => h('option', { key: id, value: id }, label)))

const Problem = ({ text }) => (text ? h('p', { className: 'bv-error', role: 'alert' }, text) : null)

const Failure = ({ t, error }) =>
  h(ErrorState, { title: t('loadFailed'), description: reason(t, error) },
    h('div', { className: 'bv-center' },
      h(Button, { variant: 'secondary', size: 'touch', onClick: refresh }, t('retry'))))

/**
 * Minus, count, plus. Every tap counts at once. The changes are sent one after the other and as a
 * difference, so that a bottle taken by chat in the meantime is not put back.
 */
function Counter({ t, scope, item, onTouch, onError }) {
  const [pending, setPending] = useState(0)
  const queue = useRef(Promise.resolve())
  const waiting = useRef(0)
  const shown = item.quantity + pending
  const name = fullName(item)

  const change = by => {
    setPending(current => current + by)
    waiting.current += 1
    onTouch?.(item.id)
    onError('')
    queue.current = queue.current.then(async () => {
      try {
        if (currentScope() === scope) { // the id belongs to this profile
          // A refresh that is running now could already contain this change, which would then show twice.
          await queryClient.cancelQueries({ queryKey: [ID, scope] })
          await show(scope, item.id, await hermes.rest(`/items/${item.id}/count`, { method: 'POST', body: { change: by } }))
        }
      } catch (cause) {
        onError(reason(t, cause))
      }
      setPending(current => current - by)
      waiting.current -= 1
      if (!waiting.current) {
        await refresh()
      }
    })
  }

  return h('div', { className: 'bv-counter', role: 'group', 'aria-label': `${name}: ${t('field_quantity')}` },
    h('button', { type: 'button', 'aria-label': t('takeOne', name), disabled: shown < 1, onClick: () => change(-1) }, '−'),
    h('output', { 'aria-live': 'polite' }, number(shown, t)),
    h('button', { type: 'button', 'aria-label': t('addOne', name), onClick: () => change(1) }, '+'))
}

// --- Add and edit --------------------------------------------------------------------------------

const EMPTY = {
  name: '', type: 'wine', quantity: '1', producer: '', vintage: '', grape: '', volume_ml: '', price: '', currency: 'EUR',
  notes: ''
}

function initialFields(item, t) {
  const fields = Object.fromEntries(Object.keys(EMPTY).map(key => [key, String(item[key] ?? '')]))
  return { ...fields, price: item.price_cents === null ? '' : (item.price_cents / 100).toFixed(2).replace('.', t('decimal')) }
}

function ItemForm({ t, scope, item, type, onDone, onCancel }) {
  const [before] = useState(() => (item ? initialFields(item, t) : { ...EMPTY, type: type || EMPTY.type }))
  const [fields, setFields] = useState(before)
  const { busy, error, run } = useAction(t)
  const set = key => value => setFields(current => ({ ...current, [key]: value }))
  const text = key => ({ value: fields[key], onChange: event => set(key)(event.target.value) })
  const digits = key => ({ ...text(key), inputMode: 'numeric', autoComplete: 'off' })

  const save = event => {
    event.preventDefault()
    run(async () => {
      if (item) {
        // Only what the user changed: the count may have changed by chat since the form was opened.
        const changes = Object.fromEntries(Object.entries(fields).filter(([key, value]) => value !== before[key]))
        if (Object.keys(changes).length) {
          await show(scope, item.id, await hermes.rest(`/items/${item.id}`, { method: 'PATCH', body: changes }))
        }
      } else {
        const { item: saved, kept } = await hermes.rest('/items', { method: 'POST', body: fields })
        await show(scope, saved.id, saved)
        const about = [fullName(saved), number(saved.quantity, t)]
        // One message at a time, and not for long: on a phone it covers the buttons at the bottom.
        host.notify({
          id: 'beverages.saved',
          ...(kept.length
            ? { kind: 'warning', durationMs: 10_000, message: t('kept', ...about, kept.map(field => t(`field_${field}`)).join(', ')) }
            : { kind: 'success', durationMs: 2_000, message: t('saved', ...about) })
        })
      }
      await refresh()
      onDone()
    })
  }

  return h('form', { className: 'bv-form', onSubmit: save },
    h('h1', null, t(item ? 'editItem' : 'newItem')),
    h('div', { className: 'bv-grid' },
      h(Field, { label: t('field_name'), wide: true },
        h(Input, { ...text('name'), required: true, maxLength: 200, autoFocus: !item })),
      h(Field, { label: t('field_type') },
        h(Choice, { value: fields.type, onChange: set('type'), options: TYPES.map(id => [id, t(`type_${id}`)]) })),
      h(Field, { label: t('field_quantity') }, h(Input, { ...digits('quantity'), required: true })),
      h(Field, { label: t('field_producer'), hint: t('optional'), wide: true },
        h(Input, { ...text('producer'), maxLength: 200 })),
      h(Field, { label: t('field_vintage'), hint: t('optional') }, h(Input, { ...digits('vintage'), maxLength: 4 })),
      h(Field, { label: t('field_volume_ml'), hint: t('optional') }, h(Input, { ...digits('volume_ml'), placeholder: '750' })),
      h(Field, { label: t('field_price'), hint: t('optional') },
        h(Input, { ...text('price'), inputMode: 'decimal', placeholder: `9${t('decimal')}50`, autoComplete: 'off' })),
      h(Field, { label: t('field_currency') }, h(Input, { ...text('currency'), maxLength: 3, autoCapitalize: 'characters' })),
      h(Field, { label: t('field_grape'), hint: t('optional'), wide: true }, h(Input, { ...text('grape'), maxLength: 200 })),
      h(Field, { label: t('field_notes'), hint: t('optional'), wide: true },
        h(Textarea, { ...text('notes'), rows: 3, maxLength: 4000 }))),
    h(Problem, { text: error }),
    h('div', { className: 'bv-row' },
      h(Button, { type: 'submit', size: 'touch', disabled: busy }, t('save')),
      h(Button, { type: 'button', variant: 'outline', size: 'touch', disabled: busy, onClick: onCancel }, t('cancel'))))
}

// --- One entry -----------------------------------------------------------------------------------

function Item({ t, scope, id, onBack, onEdit }) {
  const [deleting, setDeleting] = useState(false)
  const [error, setError] = useState('')
  const query = useApi(scope, `/items/${id}`)
  const item = query.data
  const back = h(Button, { variant: 'ghost', size: 'touch', onClick: onBack }, `‹ ${t('back')}`)

  if (!item) {
    return h(Fragment, null, h('div', { className: 'bv-line' }, back),
      query.error ? h(Failure, { t, error: query.error }) : h(Loader))
  }

  const details = [
    [t('field_type'), t(`type_${item.type}`)],
    [t('field_producer'), item.producer],
    [t('field_vintage'), item.vintage],
    [t('field_grape'), item.grape],
    [t('size'), size(item, t)],
    [t('field_price'), price(item, t)],
    [t('field_notes'), item.notes],
    [t('added'), day(item.created_at, t)],
    [t('changed'), day(item.updated_at, t)]
  ]
  return h(Fragment, null,
    h('div', { className: 'bv-line' }, back,
      h(Button, { variant: 'secondary', size: 'touch', onClick: () => onEdit(item) }, t('edit'))),
    h('div', { className: 'bv-line' },
      h('h1', { className: 'bv-grow' }, fullName(item)),
      h(Counter, { t, scope, item, onError: setError })),
    h(Problem, { text: error || (query.error && t('refreshFailed', reason(t, query.error))) }),
    h('dl', { className: 'bv-details' }, details.filter(([, value]) => value).map(([label, value]) =>
      h('div', { key: label }, h('dt', null, label), h('dd', null, value)))),
    h('div', { className: 'bv-row' },
      h(Button, { variant: 'destructiveOutline', size: 'touch', onClick: () => setDeleting(true) }, t('remove'))),
    h(ConfirmDialog, {
      open: deleting, onClose: () => setDeleting(false), destructive: true, dismissOnConfirm: true,
      title: t('deleteTitle', fullName(item)), description: t('deleteText'),
      confirmLabel: t('remove'), cancelLabel: t('cancel'),
      onConfirm: async () => {
        try {
          await hermes.rest(`/items/${id}`, { method: 'DELETE' })
        } catch (cause) {
          throw new Error(reason(t, cause)) // the dialog shows this text
        }
        await show(scope, id, null)
        onBack()
        await refresh()
      }
    }))
}

// --- Overview ------------------------------------------------------------------------------------

function Summary({ t, scope }) {
  const { data } = useApi(scope, '/summary')
  if (!data) {
    return null // the list below shows the loader or the error
  }
  return h('section', { className: 'bv-summary' },
    h('div', { className: 'bv-line' },
      h('p', null, h('b', null, number(data.bottles, t)), ` ${t('bottles', data.bottles)}`),
      data.values.length > 0 && h('div', { className: 'bv-value' },
        h('span', { className: 'bv-quiet' }, t('value')),
        data.values.map(({ currency, cents }) => h('b', { key: currency }, money(cents, currency, t))))),
    data.bottles > 0 && h('ul', { className: 'bv-types' }, Object.entries(data.by_type).map(([type, count]) =>
      h('li', { key: type }, t(`type_${type}`), ' ', h('b', null, number(count, t))))),
    data.bottles_without_price > 0 &&
      h('p', { className: 'bv-quiet' }, t('withoutPrice', data.bottles_without_price, number(data.bottles_without_price, t))))
}

function Row({ t, scope, item, onOpen, onTouch }) {
  const [error, setError] = useState('')
  const more = [item.producer, size(item, t), item.price_cents !== null && t('each', price(item, t))].filter(Boolean)
  return h('li', { className: item.quantity ? 'bv-card' : 'bv-card bv-none' },
    h('button', { type: 'button', className: 'bv-open', onClick: () => onOpen(item.id) },
      h('b', null, fullName(item)),
      more.length > 0 && h('span', { className: 'bv-quiet bv-more' }, more.map(text => h('span', { key: text }, text)))),
    h(Counter, { t, scope, item, onTouch, onError: setError }),
    h(Problem, { text: error }))
}

/**
 * Entries whose count was just changed. They stay in the list until nothing was tapped for a moment, even
 * if they do not fit the filter any more. Otherwise the next tap would hit the entry that moved up.
 */
function useTouched() {
  const [touched, setTouched] = useState(() => new Set())
  const timer = useRef()
  useEffect(() => () => clearTimeout(timer.current), [])
  const touch = id => {
    setTouched(current => new Set(current).add(id))
    clearTimeout(timer.current)
    timer.current = setTimeout(() => setTouched(new Set()), STAY_MS)
  }
  return [touched, touch]
}

function List({ t, scope, filter, setFilter, onOpen, onAdd }) {
  const { search, type, stock } = filter
  const set = key => value => setFilter(current => ({ ...current, [key]: value }))
  const [touched, touch] = useTouched()
  const query = useApi(scope, `/items?${new URLSearchParams({ q: search, type, stock: 'all' })}`)
  const found = query.data?.items ?? []
  const items = found.filter(item =>
    stock === 'all' || touched.has(item.id) || (item.quantity > 0) === (stock === 'in_stock'))

  let content
  if (!query.data) {
    content = query.error ? h(Failure, { t, error: query.error }) : h(Loader)
  } else if (items.length) {
    content = TYPES.filter(id => items.some(item => item.type === id)).map(id =>
      h('section', { key: id }, h('h2', null, t(`type_${id}`)),
        h('ul', { className: 'bv-list' }, items.filter(item => item.type === id).map(item =>
          h(Row, { key: item.id, t, scope, item, onOpen, onTouch: touch })))))
  } else if (search || type || stock !== 'in_stock') {
    content = h(EmptyState, { title: t('noMatch') })
  } else {
    content = h(EmptyState, {
      title: t(found.length ? 'noStock' : 'empty'), description: t(found.length ? 'noStockHint' : 'emptyHint')
    })
  }

  return h(Fragment, null,
    h('div', { className: 'bv-line' },
      h('h1', null, t('title')), h(Button, { size: 'touch', onClick: onAdd }, t('add'))),
    h(Summary, { t, scope }),
    h(SearchField, {
      value: search, onChange: set('search'), placeholder: t('search'), 'aria-label': t('search'), variant: 'box'
    }),
    h('div', { className: 'bv-filters' },
      h(Choice, {
        value: type, onChange: set('type'), 'aria-label': t('field_type'),
        options: [['', t('type_all')], ...TYPES.map(id => [id, t(`type_${id}`)])]
      }),
      h(Choice, {
        value: stock, onChange: set('stock'), 'aria-label': t('stock'), options: STOCKS.map(id => [id, t(`stock_${id}`)])
      })),
    query.data && query.error && h(Problem, { text: t('refreshFailed', reason(t, query.error)) }),
    content)
}

// --- Page ----------------------------------------------------------------------------------------

function Views({ scope }) {
  const t = usePluginI18n(ID)
  const [view, setView] = useState({ name: 'list' })
  const [filter, setFilter] = useState({ search: '', type: '', stock: 'in_stock' })
  const page = useRef(null)
  const go = (name, props = {}) => {
    setView({ name, ...props })
    page.current?.scrollTo(0, 0)
  }
  const list = () => go('list')
  const open = id => go('item', { id })

  const views = {
    list: () => h(List, { t, scope, filter, setFilter, onOpen: open, onAdd: () => go('form') }),
    item: () => h(Item, { t, scope, id: view.id, onBack: list, onEdit: item => go('form', { item }) }),
    form: () => {
      const leave = () => (view.item ? open(view.item.id) : list())
      return h(ItemForm, { t, scope, item: view.item, type: filter.type, onDone: leave, onCancel: leave })
    }
  }
  return h('div', { ref: page, className: 'h-full bv' }, h('style', null, STYLE), h('main', null, views[view.name]()))
}

/** With another profile, everything starts again: ids, forms and filters belong to one profile. */
function BeveragesPage() {
  const scope = useScope()
  return h(Views, { key: scope, scope })
}

// Own class names: Hermes' stylesheet only contains the utility classes that Hermes itself uses.
const STYLE = `
.bv { overflow-y: auto; color: var(--ui-text-primary); font-size: 0.875rem; line-height: 1.45; }
.bv main { max-width: 44rem; margin: 0 auto; padding: 1rem 1rem calc(2rem + env(safe-area-inset-bottom)); display: grid; gap: 1rem; }
.bv main > *, .bv section, .bv form { min-width: 0; }
.bv h1 { font-size: 1.25rem; font-weight: 600; overflow-wrap: anywhere; }
.bv h2 { font-size: 0.8125rem; font-weight: 600; color: var(--ui-text-secondary); margin-bottom: 0.375rem; }
.bv-form { display: grid; gap: 0.75rem; }
.bv-row { display: flex; flex-wrap: wrap; align-items: center; gap: 0.5rem; }
.bv-line { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 0.5rem; min-width: 0; }
.bv-center { display: flex; justify-content: center; }
.bv-grow { flex: 1 1 10rem; min-width: 0; }
.bv-quiet, .bv em { color: var(--ui-text-secondary); font-style: normal; }
.bv-error { color: var(--ui-red); overflow-wrap: anywhere; }
.bv-summary { display: grid; gap: 0.75rem; padding: 0.875rem 1rem; border: 1px solid var(--ui-stroke-secondary);
  border-radius: 0.75rem; background: var(--ui-bg-card); }
.bv-summary > .bv-line { align-items: end; }
.bv-summary p > b { font-size: 1.75rem; line-height: 1.1; font-weight: 600; }
.bv-value { display: grid; justify-items: end; }
.bv-value b { font-size: 1.125rem; font-weight: 600; }
.bv-types { display: flex; flex-wrap: wrap; gap: 0.375rem; }
.bv-types li { padding: 0.125rem 0.5rem; border-radius: 1rem; background: var(--ui-bg-tertiary); }
.bv-filters { display: grid; grid-template-columns: 1fr 1fr; gap: 0.5rem; }
.bv-list { display: grid; gap: 0.5rem; }
.bv-card { display: flex; flex-wrap: wrap; align-items: center; gap: 0 0.5rem; min-height: 3.75rem; padding-inline-end: 0.5rem;
  border: 1px solid var(--ui-stroke-secondary); border-radius: 0.5rem; background: var(--ui-bg-card); }
.bv-card > .bv-error { flex-basis: 100%; padding: 0 0.75rem 0.5rem; }
.bv-open { flex: 1 1 8rem; min-width: 0; padding: 0.625rem 0 0.625rem 0.75rem; text-align: start; cursor: pointer; }
.bv-open > * { display: block; overflow-wrap: anywhere; }
.bv-open .bv-more { display: flex; flex-wrap: wrap; gap: 0 0.75rem; }
.bv-none .bv-open { opacity: 0.6; }
.bv-counter { display: flex; align-items: center; }
.bv-counter output { min-width: 2rem; text-align: center; font-size: 1rem; font-weight: 600; font-variant-numeric: tabular-nums; }
.bv-counter button { width: 2.75rem; height: 2.75rem; border-radius: 0.5rem; font-size: 1.25rem; line-height: 1; cursor: pointer;
  background: var(--ui-bg-tertiary); touch-action: manipulation; }
.bv-counter button:disabled { opacity: 0.4; cursor: default; }
.bv-details > div { display: grid; grid-template-columns: 9rem 1fr; gap: 0.5rem; padding: 0.625rem 0; border-top: 1px solid var(--ui-stroke-tertiary); }
.bv-details dt { color: var(--ui-text-secondary); }
.bv-details dd { min-width: 0; white-space: pre-wrap; overflow-wrap: anywhere; }
.bv-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 0.75rem; }
.bv-field { display: grid; gap: 0.25rem; align-content: start; min-width: 0; }
.bv-wide { grid-column: 1 / -1; }
.bv-field input, .bv-select { width: 100%; min-height: 2.25rem; }
.bv-select { padding: 0 0.5rem; border: 1px solid var(--ui-stroke-secondary); border-radius: 0.25rem;
  background: var(--ui-bg-tertiary); color: var(--ui-text-primary); }
.bv-select option { background: var(--ui-bg-elevated); color: var(--ui-text-primary); }
.bv-open:focus-visible, .bv-counter button:focus-visible, .bv-select:focus-visible { outline: 2px solid var(--ui-accent); outline-offset: 2px; }
@media (hover: hover) {
  .bv-open:hover b { text-decoration: underline; }
  .bv-counter button:not(:disabled):hover { background: var(--chrome-action-hover); }
}
@media (pointer: coarse) {
  /* Hermes' own rule for fields is more specific, and too small for a finger. */
  .bv-field input, .bv-select { min-height: 2.75rem !important; }
  /* iOS zooms into any field with text smaller than 16px. */
  .bv input, .bv-select, .bv textarea { font-size: 1rem; }
}
`

/**
 * Makes the page's address work for bookmarks and when the browser reloads. Hermes only knows the address
 * once this plugin is loaded. Until then, it takes "beverages" for a chat, does not find it, and goes home.
 */
function returnToPage() {
  const opened = performance.getEntriesByType('navigation')[0]?.name ?? ''
  if (!opened.endsWith(`#${PATH}`) || performance.now() > 60_000) {
    return // opened elsewhere, or the plugin was only switched on now
  }
  const until = performance.now() + 5_000
  const timer = setInterval(() => {
    const wentHome = window.location.hash === '#/'
    if (wentHome) {
      host.navigate(PATH)
    }
    if (wentHome || performance.now() > until) {
      clearInterval(timer)
    }
  }, 50)
}

export default {
  id: ID,
  name: 'Beverages',
  register(ctx) {
    hermes = ctx
    ctx.i18n.register({ en, de })
    ctx.register({ id: 'page', area: ROUTES_AREA, data: { path: PATH }, render: () => h(BeveragesPage) })

    const registerLabels = () => ctx.registerMany([
      { id: 'nav', area: SIDEBAR_NAV_AREA, data: { path: PATH, label: ctx.i18n.t('title'), codicon: 'coffee' } },
      {
        id: 'open',
        area: PALETTE_AREA,
        data: {
          id: 'beverages.open', label: ctx.i18n.t('title'), keywords: ['beverage', 'bottle', 'wine', 'getränk', 'flasche', 'wein'],
          run: () => host.navigate(PATH)
        }
      }
    ])
    let disposeLabels = registerLabels()
    ctx.i18n.onLocaleChange(() => {
      disposeLabels()
      disposeLabels = registerLabels()
    })
    returnToPage()
  }
}
