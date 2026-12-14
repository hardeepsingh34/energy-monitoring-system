import {
  useEffect,
  useState,
  useCallback,
} from "react";


const initialState = {
  data: null,
  loading: false,
  refreshing: false,
  error: null,
  updatedAt: null,
};


export function usePollingResource({
  resourceKey,
  fetcher,
  interval = 5000,
  enabled = true,
}) {

  const [state, setState] = useState({
    ...initialState,
    key: null,
  });

  const [refreshVersion, setRefreshVersion] =
    useState(0);


  const refresh = useCallback(() => {

    setRefreshVersion(
      previous => previous + 1
    );

  }, []);


  useEffect(() => {

    if (!enabled || !resourceKey) {

      setState({
        ...initialState,
        key: resourceKey,
      });

      return;

    }

    let active = true;

    let timer = null;

    let controller = null;


    const execute = async () => {

      if (!active) return;

      controller = new AbortController();

      setState(previous => {

        const sameResource =
          previous.key === resourceKey;

        return {
          ...(sameResource
            ? previous
            : initialState),

          key: resourceKey,

          loading:
            !sameResource ||
            previous.data === null,

          refreshing:
            sameResource &&
            previous.data !== null,

          error: null,
        };

      });


      try {

        const response = await fetcher(
          controller.signal
        );

        if (!active) return;

        setState({
          key: resourceKey,
          data: response,
          loading: false,
          refreshing: false,
          error: null,
          updatedAt: Date.now(),
        });

      } catch (error) {

        if (
          !active ||
          controller.signal.aborted
        ) {
          return;
        }

        setState(previous => ({
          ...previous,

          loading: false,

          refreshing: false,

          error:
            typeof error.response?.data?.detail
              === "string"
              ? error.response.data.detail
              : error.message ||
                "Unable to retrieve data",
        }));

      } finally {

        if (
          active &&
          Number.isFinite(interval) &&
          interval > 0
        ) {

          timer = setTimeout(
            execute,
            interval
          );

        }

      }

    };


    execute();


    return () => {

      active = false;

      if (timer !== null) {

        clearTimeout(timer);

      }

      controller?.abort();

    };

  }, [
    resourceKey,
    fetcher,
    interval,
    enabled,
    refreshVersion,
  ]);


  const visibleState =
    enabled && state.key === resourceKey
      ? state
      : {
          ...initialState,
          loading: enabled && !!resourceKey,
        };


  return {
    ...visibleState,
    refresh,
  };

}