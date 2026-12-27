/** Replace abbreviations of the timetable data by the full station names. */
export function withFullNames(network, fullNames) {
  return {
    ...network,
    stops: network.stops.map((stop) =>
      Object.hasOwn(fullNames, stop.name) ? { ...stop, name: fullNames[stop.name] } : stop),
  };
}
